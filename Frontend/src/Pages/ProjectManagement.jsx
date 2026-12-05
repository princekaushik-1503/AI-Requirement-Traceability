import React, { useEffect, useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

export default function ProjectManagement({ activeProject, setActiveProject, onActiveProjectChange }) {
  const [name, setName] = useState('');
  const [desc, setDesc] = useState('');
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    setError('');

    API.get('/projects')
      .then(({ data }) => {
        if (!mounted) return;
        setProjects(data);
        setActiveProject((current) => {
          if (current && data.some((project) => project.id === current.id)) return current;
          return data[0] || null;
        });
      })
      .catch((requestError) => {
        if (mounted) setError(getApiErrorMessage(requestError, 'Could not load projects.'));
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, [setActiveProject]);

  const handleCreate = async (event) => {
    event.preventDefault();
    setError('');
    setSuccess('');
    setSubmitting(true);

    try {
      const { data: project } = await API.post('/projects', { name, description: desc });
      setProjects((current) => [...current, project]);
      onActiveProjectChange(project);
      setName('');
      setDesc('');
      setSuccess('Project "' + project.name + '" created successfully.');
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Could not create the project.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">?? Project Creation &amp; Management</h2>
      {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg">{error}</div>}
      {success && <div role="status" className="bg-emerald-500/20 border border-emerald-500/50 text-emerald-300 text-sm p-3 rounded-lg">{success}</div>}
      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Create New Project</h3>
          <form onSubmit={handleCreate} className="space-y-4">
            <div>
              <label htmlFor="project-name" className="block text-xs font-medium text-slate-300 mb-1">Project Name</label>
              <input
                id="project-name"
                type="text"
                required
                maxLength={160}
                value={name}
                onChange={(event) => setName(event.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label htmlFor="project-description" className="block text-xs font-medium text-slate-300 mb-1">Description</label>
              <textarea
                id="project-description"
                rows="3"
                maxLength={10000}
                value={desc}
                onChange={(event) => setDesc(event.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="bg-blue-600 hover:bg-blue-500 disabled:opacity-60 text-white px-4 py-2 rounded-lg font-medium transition-all"
            >
              {submitting ? 'Creating...' : 'Create Project'}
            </button>
          </form>
        </div>

        <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Select Active Project</h3>
          {loading && <p className="text-sm text-slate-400">Loading projects...</p>}
          {!loading && projects.length === 0 && (
            <p className="text-sm text-slate-400">No projects yet. Create one to get started.</p>
          )}
          {!loading && projects.length > 0 && (
            <div className="space-y-3">
              {projects.map((project) => (
                <div key={project.id} className="flex items-center justify-between gap-3 bg-slate-900 p-4 rounded-lg border border-slate-700/60">
                  <span className="font-medium text-slate-200">{project.name}</span>
                  <button
                    type="button"
                    aria-pressed={activeProject?.id === project.id}
                    onClick={() => (onActiveProjectChange || setActiveProject)(project)}
                    className="bg-emerald-600/20 text-emerald-400 hover:bg-emerald-600/30 border border-emerald-500/30 px-3 py-1.5 rounded-lg text-sm transition-all"
                  >
                    {activeProject?.id === project.id ? 'Active Project' : 'Set Active'}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
