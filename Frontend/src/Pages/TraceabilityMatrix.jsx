import React, { useEffect, useMemo, useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

export default function TraceabilityMatrix({ projectId }) {
  const [requirements, setRequirements] = useState([]);
  const [components, setComponents] = useState([]);
  const [testCases, setTestCases] = useState([]);
  const [links, setLinks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    setRequirements([]);
    setComponents([]);
    setTestCases([]);
    setLinks([]);
    setError('');
    if (!projectId) {
      setLoading(false);
      return () => { mounted = false; };
    }

    setLoading(true);
    Promise.all([
      API.get('/projects/' + projectId + '/requirements'),
      API.get('/projects/' + projectId + '/components', { params: { limit: 2000 } }),
      API.get('/projects/' + projectId + '/tests', { params: { limit: 2000 } }),
      API.get('/projects/' + projectId + '/traceability-links'),
    ])
      .then(([requirementResponse, componentResponse, testResponse, linkResponse]) => {
        if (!mounted) return;
        setRequirements(requirementResponse.data);
        setComponents(componentResponse.data);
        setTestCases(testResponse.data);
        setLinks(linkResponse.data);
      })
      .catch((requestError) => {
        if (mounted) setError(getApiErrorMessage(requestError, 'Could not load the project traceability data.'));
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => { mounted = false; };
  }, [projectId]);

  const componentById = useMemo(() => new Map(components.map((item) => [item.id, item])), [components]);
  const testById = useMemo(() => new Map(testCases.map((item) => [item.id, item])), [testCases]);
  const requirementById = useMemo(() => new Map(requirements.map((item) => [item.id, item])), [requirements]);
  const activeLinks = links.filter((link) => link.active !== false);

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">🔗 Requirement Traceability Matrix (RTM)</h2>
      {!projectId && <p className="text-sm text-slate-400">Select a project to view its traceability data.</p>}
      {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg">{error}</div>}
      {loading && <p role="status" className="text-sm text-slate-400">Loading requirements, extracted records, and saved links...</p>}
      {projectId && !loading && !error && (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
          <p className="text-xs text-slate-400 mb-4">Only saved traceability relationships are shown. Current links are manually established and retain their recorded origin and provenance; AI-generated suggestions are not yet integrated. This view does not infer coverage.</p>
          {requirements.length === 0 ? (
            <p className="text-sm text-slate-400">No requirements are saved for this project.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-slate-900 text-slate-400 uppercase text-xs">
                  <tr>
                    <th className="p-3">Requirement</th>
                    <th className="p-3">Saved Code Links</th>
                    <th className="p-3">Saved Test Links</th>
                    <th className="p-3">Link Origin / Provenance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-700/50">
                  {requirements.map((requirement) => {
                    const requirementLinks = activeLinks.filter((link) => link.requirement_id === requirement.id);
                    const codeLinks = requirementLinks.filter((link) => link.code_component_id != null);
                    const testLinks = requirementLinks.filter((link) => link.test_case_id != null);
                    return (
                      <tr key={requirement.id}>
                        <td className="p-3 align-top">
                          <div className="font-mono text-blue-400">{requirement.public_id || ('REQ-' + requirement.id)}</div>
                          <div className="text-white mt-1">{requirement.title}</div>
                          <div className="text-xs text-slate-500 mt-1">Backend ID: {requirement.id}</div>
                        </td>
                        <td className="p-3 align-top">
                          {codeLinks.length ? codeLinks.map((link) => {
                            const component = componentById.get(link.code_component_id);
                            return <div key={link.id} className="mb-2 font-mono text-xs text-amber-300">{component?.qualified_name || ('Code component #' + link.code_component_id)} <span className="text-slate-500">(ID {link.code_component_id})</span></div>;
                          }) : <span className="text-slate-500">No saved code link</span>}
                        </td>
                        <td className="p-3 align-top">
                          {testLinks.length ? testLinks.map((link) => {
                            const testCase = testById.get(link.test_case_id);
                            return <div key={link.id} className="mb-2 font-mono text-xs text-emerald-300">{testCase?.qualified_name || ('Test case #' + link.test_case_id)} <span className="text-slate-500">(ID {link.test_case_id})</span></div>;
                          }) : <span className="text-slate-500">No saved test link</span>}
                        </td>
                        <td className="p-3 align-top">
                          {requirementLinks.length ? requirementLinks.map((link) => (
                            <div key={link.id} className="mb-2 text-xs">
                              <div className="text-purple-300">{link.origin || 'Recorded link'}</div>
                              {link.provenance && <div className="text-slate-400 mt-1">{link.provenance}</div>}
                              <div className="text-slate-500">Link #{link.id}</div>
                            </div>
                          )) : <span className="text-slate-500">No saved links</span>}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
          {activeLinks.some((link) => !requirementById.has(link.requirement_id)) && (
            <p className="text-xs text-amber-300 mt-4">Some saved links refer to requirements not present in the current project response.</p>
          )}
          {requirements.length > 0 && activeLinks.length === 0 && <p className="text-sm text-slate-400 mt-4">No traceability links have been saved for this project yet.</p>}
        </div>
      )}
    </div>
  );
}
