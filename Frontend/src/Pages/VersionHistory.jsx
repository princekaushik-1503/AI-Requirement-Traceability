import React, { useEffect, useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

const formatDate = (value) => value ? new Date(value).toLocaleString() : 'Date unavailable';

export default function VersionHistory({ projectId }) {
  const [requirements, setRequirements] = useState([]);
  const [selectedRequirementId, setSelectedRequirementId] = useState('');
  const [versions, setVersions] = useState([]);
  const [changes, setChanges] = useState([]);
  const [fromVersion, setFromVersion] = useState('');
  const [toVersion, setToVersion] = useState('');
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(false);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState('');
  const [compareError, setCompareError] = useState('');

  useEffect(() => {
    let mounted = true;
    setRequirements([]);
    setVersions([]);
    setChanges([]);
    setSelectedRequirementId('');
    setComparison(null);
    setError('');
    if (!projectId) {
      setLoading(false);
      return () => { mounted = false; };
    }
    setLoading(true);
    Promise.all([
      API.get('/projects/' + projectId + '/requirements'),
      API.get('/projects/' + projectId + '/changes'),
    ])
      .then(([requirementResponse, changeResponse]) => {
        if (!mounted) return;
        setRequirements(requirementResponse.data);
        setChanges(changeResponse.data);
        setSelectedRequirementId(requirementResponse.data[0]?.id ? String(requirementResponse.data[0].id) : '');
      })
      .catch((requestError) => {
        if (mounted) setError(getApiErrorMessage(requestError, 'Could not load requirement history.'));
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => { mounted = false; };
  }, [projectId]);

  useEffect(() => {
    let mounted = true;
    setVersions([]);
    setComparison(null);
    setCompareError('');
    if (!selectedRequirementId) return () => { mounted = false; };
    API.get('/requirements/' + selectedRequirementId + '/versions')
      .then(({ data }) => {
        if (!mounted) return;
        setVersions(data);
        const ordered = [...data].sort((a, b) => a.version_number - b.version_number);
        setFromVersion(ordered.length > 1 ? String(ordered[0].version_number) : '');
        setToVersion(ordered.length > 1 ? String(ordered[ordered.length - 1].version_number) : '');
      })
      .catch((requestError) => {
        if (mounted) setError(getApiErrorMessage(requestError, 'Could not load versions for this requirement.'));
      });
    return () => { mounted = false; };
  }, [selectedRequirementId]);

  const selectedRequirement = requirements.find((item) => String(item.id) === selectedRequirementId);
  const requirementChanges = changes.filter((item) =>
    String(item.entity_id) === selectedRequirementId && item.entity_type === 'requirement'
  );

  const compareVersions = async () => {
    if (!selectedRequirementId || !fromVersion || !toVersion) return;
    setComparing(true);
    setCompareError('');
    setComparison(null);
    try {
      const { data } = await API.get('/requirements/' + selectedRequirementId + '/versions/compare', {
        params: { from_version: Number(fromVersion), to_version: Number(toVersion) },
      });
      setComparison(data);
    } catch (requestError) {
      setCompareError(getApiErrorMessage(requestError, 'Could not compare the selected versions.'));
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">📜 Requirement Version History &amp; Changes</h2>
      {!projectId && <p className="text-sm text-slate-400">Select a project to view requirement versions.</p>}
      {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg">{error}</div>}
      {loading && <p role="status" className="text-sm text-slate-400">Loading requirements and project changes...</p>}
      {projectId && !loading && !error && (
        <div className="space-y-6">
          {requirements.length === 0 ? <p className="text-sm text-slate-400">No requirements are available for version history.</p> : (
            <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 space-y-6">
              <div>
                <label htmlFor="history-requirement" className="block text-xs font-semibold text-slate-400 uppercase mb-2">Select Requirement</label>
                <select id="history-requirement" value={selectedRequirementId} onChange={(event) => setSelectedRequirementId(event.target.value)} className="w-full md:w-96 bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white">
                  {requirements.map((item) => <option key={item.id} value={item.id}>{item.public_id || ('REQ-' + item.id)}: {item.title}</option>)}
                </select>
              </div>
              {selectedRequirement && <p className="text-sm text-slate-300">Showing saved versions for <span className="text-white font-semibold">{selectedRequirement.title}</span> · requirement ID {selectedRequirement.id}</p>}
              {versions.length === 0 ? <p className="text-sm text-slate-400">No version records were returned.</p> : (
                <div className="border-l-2 border-slate-700 pl-6 space-y-6">
                  {[...versions].sort((a, b) => b.version_number - a.version_number).map((version, index) => (
                    <div key={version.id || version.version_number} className="relative">
                      <div className={'absolute -left-[31px] top-1.5 w-3 h-3 rounded-full ' + (index === 0 ? 'bg-blue-500' : 'bg-slate-600')}></div>
                      <div className="text-sm font-semibold text-white">v{version.version_number}{index === 0 ? ' (Latest)' : ''}</div>
                      <div className="text-xs text-slate-400">{formatDate(version.created_at)}{version.created_by ? ' · user #' + version.created_by : ''}</div>
                      {version.change_note && <p className="text-sm text-slate-300 mt-2">{version.change_note}</p>}
                      <details className="mt-2">
                        <summary className="cursor-pointer text-xs text-blue-300">View saved requirement text</summary>
                        <pre className="whitespace-pre-wrap text-sm text-slate-300 mt-2 bg-slate-900 rounded-lg p-3">{version.description || '(No description recorded)'}</pre>
                      </details>
                    </div>
                  ))}
                </div>
              )}
              {versions.length > 1 && (
                <div className="border-t border-slate-700 pt-5 space-y-4">
                  <h3 className="text-lg font-semibold text-white">Deterministic Text Comparison</h3>
                  <p className="text-xs text-slate-400">This is a backend-generated unified text diff. It does not perform AI or semantic drift analysis.</p>
                  <div className="flex flex-wrap items-end gap-3">
                    <label className="text-xs text-slate-400">Previous version<select value={fromVersion} onChange={(event) => setFromVersion(event.target.value)} className="block mt-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white">{versions.map((version) => <option key={version.version_number} value={version.version_number}>v{version.version_number}</option>)}</select></label>
                    <label className="text-xs text-slate-400">Current version<select value={toVersion} onChange={(event) => setToVersion(event.target.value)} className="block mt-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white">{versions.map((version) => <option key={version.version_number} value={version.version_number}>v{version.version_number}</option>)}</select></label>
                    <button type="button" onClick={compareVersions} disabled={!fromVersion || !toVersion || comparing || fromVersion === toVersion} className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-4 py-2 rounded-lg text-sm">{comparing ? 'Comparing...' : 'Compare Versions'}</button>
                  </div>
                  {compareError && <div role="alert" className="text-sm text-red-300">{compareError}</div>}
                  {comparison && <div role="status" className="bg-slate-900 border border-slate-700 rounded-lg p-4"><p className="text-sm text-slate-300 mb-2">{comparison.identical ? 'The selected requirement texts are identical.' : 'Text changes between v' + fromVersion + ' and v' + toVersion + ':'}</p><pre className="whitespace-pre-wrap overflow-x-auto text-xs text-slate-200">{comparison.unified_diff || '(No text diff returned)'}</pre></div>}
                </div>
              )}
              <div className="border-t border-slate-700 pt-5">
                <h3 className="text-lg font-semibold text-white mb-3">Recorded Requirement Change History</h3>
                {requirementChanges.length === 0 ? <p className="text-sm text-slate-400">No requirement change records were returned for this requirement.</p> : <ul className="space-y-3">{requirementChanges.map((change) => <li key={change.id} className="bg-slate-900 rounded-lg p-3"><div className="text-sm text-white">{change.summary || change.action}</div><div className="text-xs text-slate-400 mt-1">{formatDate(change.created_at)} · {change.action} · record #{change.id}</div></li>)}</ul>}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
