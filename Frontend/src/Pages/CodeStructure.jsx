import React, { useEffect, useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

const fileName = (filesById, id) => filesById.get(id) || ('File #' + id);

export default function CodeStructure({ projectId, sourceSnapshotId, testSnapshotId }) {
  const [components, setComponents] = useState([]);
  const [dependencies, setDependencies] = useState([]);
  const [testCases, setTestCases] = useState([]);
  const [sourceFiles, setSourceFiles] = useState(new Map());
  const [testFiles, setTestFiles] = useState(new Map());
  const [resolvedSourceSnapshotId, setResolvedSourceSnapshotId] = useState(null);
  const [resolvedTestSnapshotId, setResolvedTestSnapshotId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    setComponents([]);
    setDependencies([]);
    setTestCases([]);
    setSourceFiles(new Map());
    setTestFiles(new Map());
    setResolvedSourceSnapshotId(null);
    setResolvedTestSnapshotId(null);

    if (!projectId) {
      setLoading(false);
      return () => { mounted = false; };
    }

    const load = async () => {
      setLoading(true);
      setError('');
      try {
        const { data: snapshots } = await API.get('/projects/' + projectId + '/files');
        const sourceId = sourceSnapshotId ?? snapshots.find((item) => item.kind === 'source')?.id ?? null;
        const testsId = testSnapshotId ?? snapshots.find((item) => item.kind === 'tests')?.id ?? null;
        if (!mounted) return;
        setResolvedSourceSnapshotId(sourceId);
        setResolvedTestSnapshotId(testsId);

        const sourceParams = sourceId ? { params: { snapshot_id: sourceId, limit: 2000 } } : {};
        const dependencyParams = sourceId ? { params: { snapshot_id: sourceId, limit: 5000 } } : {};
        const testParams = testsId ? { params: { snapshot_id: testsId, limit: 2000 } } : {};
        const [componentResponse, dependencyResponse, testResponse, sourceFileResponse, testFileResponse] =
          await Promise.all([
            API.get('/projects/' + projectId + '/components', sourceParams),
            API.get('/projects/' + projectId + '/dependencies', dependencyParams),
            API.get('/projects/' + projectId + '/tests', testParams),
            sourceId ? API.get('/source-snapshots/' + sourceId + '/files') : Promise.resolve({ data: [] }),
            testsId ? API.get('/source-snapshots/' + testsId + '/files') : Promise.resolve({ data: [] }),
          ]);
        if (!mounted) return;
        setComponents(componentResponse.data);
        setDependencies(dependencyResponse.data);
        setTestCases(testResponse.data);
        setSourceFiles(new Map(sourceFileResponse.data.map((file) => [file.id, file.relative_path])));
        setTestFiles(new Map(testFileResponse.data.map((file) => [file.id, file.relative_path])));
      } catch (requestError) {
        if (mounted) setError(getApiErrorMessage(requestError, 'Could not load code analysis results.'));
      } finally {
        if (mounted) setLoading(false);
      }
    };

    load();
    return () => { mounted = false; };
  }, [projectId, sourceSnapshotId, testSnapshotId]);

  const classCount = components.filter((item) => item.component_type === 'class').length;
  const callableCount = components.filter((item) =>
    ['function', 'async_function', 'method', 'async_method'].includes(item.component_type)
  ).length;

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">🔍 Extracted Classes, Functions &amp; Dependencies</h2>
      {!projectId && <p className="text-sm text-slate-400">Select a project to view its analysis.</p>}
      {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg">{error}</div>}
      {loading && <p role="status" className="text-sm text-slate-400">Loading saved analysis...</p>}
      {projectId && !loading && !error && (
        <>
          <div className="grid md:grid-cols-3 gap-4">
            <div className="bg-slate-800 p-4 border border-slate-700 rounded-xl text-center">
              <div className="text-3xl font-bold text-blue-400">{classCount}</div>
              <div className="text-xs text-slate-400 uppercase mt-1">Classes</div>
            </div>
            <div className="bg-slate-800 p-4 border border-slate-700 rounded-xl text-center">
              <div className="text-3xl font-bold text-emerald-400">{callableCount}</div>
              <div className="text-xs text-slate-400 uppercase mt-1">Functions &amp; Methods</div>
            </div>
            <div className="bg-slate-800 p-4 border border-slate-700 rounded-xl text-center">
              <div className="text-3xl font-bold text-purple-400">{dependencies.length}</div>
              <div className="text-xs text-slate-400 uppercase mt-1">Dependencies</div>
            </div>
          </div>
          {(resolvedSourceSnapshotId || resolvedTestSnapshotId) && (
            <p className="text-xs text-slate-400">
              Source snapshot: {resolvedSourceSnapshotId || 'none'} · Test snapshot: {resolvedTestSnapshotId || 'none'}
            </p>
          )}
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-4">AST Analysis Components</h3>
            {components.length === 0 ? (
              <p className="text-sm text-slate-400">No code components were extracted for this project.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm text-slate-300">
                  <thead className="bg-slate-900 text-slate-400 uppercase text-xs">
                    <tr>
                      <th className="p-3">Component Type</th>
                      <th className="p-3">Qualified Name</th>
                      <th className="p-3">Source File</th>
                      <th className="p-3">Lines</th>
                      <th className="p-3">Arguments</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700/50">
                    {components.map((component) => (
                      <tr key={component.id}>
                        <td className="p-3 font-semibold text-indigo-400">{component.component_type}</td>
                        <td className="p-3 font-mono text-white">{component.qualified_name}</td>
                        <td className="p-3 text-slate-400">{fileName(sourceFiles, component.source_file_id)}</td>
                        <td className="p-3">{component.line_number}-{component.end_line_number}</td>
                        <td className="p-3 font-mono text-xs">{component.arguments.join(', ') || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-4">Static Dependencies</h3>
            {dependencies.length === 0 ? (
              <p className="text-sm text-slate-400">No dependencies were extracted for this source snapshot.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm text-slate-300">
                  <thead className="bg-slate-900 text-slate-400 uppercase text-xs">
                    <tr>
                      <th className="p-3">Type</th>
                      <th className="p-3">Target</th>
                      <th className="p-3">Source File</th>
                      <th className="p-3">Line</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700/50">
                    {dependencies.map((dependency) => (
                      <tr key={dependency.id}>
                        <td className="p-3 text-purple-300">{dependency.dependency_type}</td>
                        <td className="p-3 font-mono">{dependency.target_name}</td>
                        <td className="p-3 text-slate-400">{fileName(sourceFiles, dependency.source_file_id)}</td>
                        <td className="p-3">{dependency.line_number}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-2">Detected Test Candidates</h3>
            <p className="text-xs text-slate-400 mb-4">These are statically identified test functions/methods. The backend does not execute them.</p>
            {testCases.length === 0 ? (
              <p className="text-sm text-slate-400">No test candidates were detected for this project.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm text-slate-300">
                  <thead className="bg-slate-900 text-slate-400 uppercase text-xs">
                    <tr>
                      <th className="p-3">Test Candidate</th>
                      <th className="p-3">Framework</th>
                      <th className="p-3">Test File</th>
                      <th className="p-3">Lines</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700/50">
                    {testCases.map((testCase) => (
                      <tr key={testCase.id}>
                        <td className="p-3 font-mono text-white">{testCase.qualified_name}</td>
                        <td className="p-3">{testCase.framework}</td>
                        <td className="p-3 text-slate-400">{fileName(testFiles, testCase.source_file_id)}</td>
                        <td className="p-3">{testCase.line_number}-{testCase.end_line_number}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
