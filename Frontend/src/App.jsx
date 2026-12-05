import React, { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import API from './Api/axios';
import Navbar from './Components/Navbar';
import Sidebar from './Components/Sidebar';

import AuthPage from './Pages/Authpage';
import ProjectManagement from './Pages/ProjectManagement';
import RequirementsManagement from './Pages/RequirementsManagement';
import CodeUpload from './Pages/CodeUpload';
import CodeStructure from './Pages/CodeStructure';
import TraceabilityMatrix from './Pages/TraceabilityMatrix';
import VersionHistory from './Pages/VersionHistory';
import ImpactAnalysis from './Pages/ImpactAnalysis';

export default function App() {
  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [activeProject, setActiveProject] = useState(null);
  const [sourceSnapshotId, setSourceSnapshotId] = useState(null);
  const [testSnapshotId, setTestSnapshotId] = useState(null);

  useEffect(() => {
    let mounted = true;
    const token = localStorage.getItem('token');

    if (!token) {
      setAuthChecking(false);
      return () => { mounted = false; };
    }

    API.get('/auth/me')
      .then(({ data }) => {
        if (mounted) setUser(data);
      })
      .catch(() => {
        localStorage.removeItem('token');
        if (mounted) setUser(null);
      })
      .finally(() => {
        if (mounted) setAuthChecking(false);
      });

    return () => { mounted = false; };
  }, []);

  const handleProjectChange = (project) => {
    if (activeProject?.id !== project?.id) {
      setSourceSnapshotId(null);
      setTestSnapshotId(null);
    }
    setActiveProject(project);
  };

  const handleSnapshotUploaded = (kind, snapshot) => {
    if (kind === 'source') setSourceSnapshotId(snapshot.id);
    if (kind === 'tests') setTestSnapshotId(snapshot.id);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setUser(null);
    setActiveProject(null);
    setSourceSnapshotId(null);
    setTestSnapshotId(null);
  };

  if (authChecking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900 text-slate-300">
        Checking your session...
      </div>
    );
  }

  if (!user) {
    return <AuthPage onLoginSuccess={setUser} />;
  }

  return (
    <Router>
      <div className="min-h-screen bg-slate-900 flex flex-col">
        <Navbar
          username={user.email}
          activeProject={activeProject?.name || ''}
          onLogout={handleLogout}
        />
        <div className="flex flex-1">
          <Sidebar />
          <main className="flex-1 p-8">
            <Routes>
              <Route path="/" element={<Navigate to="/projects" replace />} />
              <Route
                path="/projects"
                element={
                  <ProjectManagement
                    activeProject={activeProject}
                    setActiveProject={setActiveProject}
                    onActiveProjectChange={handleProjectChange}
                  />
                }
              />
              <Route
                path="/requirements"
                element={<RequirementsManagement projectId={activeProject?.id} />}
              />
              <Route
                path="/upload"
                element={
                  <CodeUpload
                    projectId={activeProject?.id}
                    onSnapshotUploaded={handleSnapshotUploaded}
                  />
                }
              />
              <Route
                path="/structure"
                element={
                  <CodeStructure
                    projectId={activeProject?.id}
                    sourceSnapshotId={sourceSnapshotId}
                    testSnapshotId={testSnapshotId}
                  />
                }
              />
              <Route path="/rtm" element={<TraceabilityMatrix projectId={activeProject?.id} />} />
              <Route path="/history" element={<VersionHistory projectId={activeProject?.id} />} />
              <Route path="/impact" element={<ImpactAnalysis projectId={activeProject?.id} />} />
            </Routes>
          </main>
        </div>
      </div>
    </Router>
  );
}