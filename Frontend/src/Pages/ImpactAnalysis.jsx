import React, { useEffect, useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

const riskStyle = (level) => {
  const l = String(level || '').toLowerCase();
  if (l === 'high') return 'bg-red-500/20 text-red-300 border-red-500/50';
  if (l === 'medium') return 'bg-yellow-500/20 text-yellow-300 border-yellow-500/50';
  if (l === 'low') return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/50';
  return 'bg-slate-700 text-slate-300 border-slate-600';
};

const Chip = ({ children, tone = 'slate' }) => {
  const tones = {
    slate: 'bg-slate-700 text-slate-200',
    green: 'bg-emerald-500/20 text-emerald-300',
    red: 'bg-red-500/20 text-red-300',
  };
  return <span className={'inline-block text-xs px-2 py-1 rounded-md mr-2 mb-2 ' + tones[tone]}>{children}</span>;
};

const asList = (value) => (Array.isArray(value) ? value : []);

export default function ImpactAnalysis({ projectId }) {
  const [requirements, setRequirements] = useState([]);
  const [requirementId, setRequirementId] = useState('');
  const [versions, setVersions] = useState([]);
  const [fromVersion, setFromVersion] = useState('');
  const [toVersion, setToVersion] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;
    setRequirements([]); setRequirementId(''); setVersions([]); setResult(null); setError('');
    if (!projectId) return () => { mounted = false; };
    setLoading(true);
    API.get('/projects/' + projectId + '/requirements')
      .then(({ data }) => {
        if (!mounted) return;
        setRequirements(data);
        setRequirementId(data[0]?.id ? String(data[0].id) : '');
      })
      .catch((e) => { if (mounted) setError(getApiErrorMessage(e, 'Could not load requirements.')); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [projectId]);

  useEffect(() => {
    let mounted = true;
    setVersions([]); setResult(null); setFromVersion(''); setToVersion('');
    if (!requirementId) return () => { mounted = false; };
    API.get('/requirements/' + requirementId + '/versions')
      .then(({ data }) => {
        if (!mounted) return;
        setVersions(data);
        const ordered = [...data].sort((a, b) => a.version_number - b.version_number);
        if (ordered.length > 1) {
          setFromVersion(String(ordered[ordered.length - 2].version_number));
          setToVersion(String(ordered[ordered.length - 1].version_number));
        }
      })
      .catch((e) => { if (mounted) setError(getApiErrorMessage(e, 'Could not load versions.')); });
    return () => { mounted = false; };
  }, [requirementId]);

  const runAnalysis = async () => {
    if (!requirementId || !fromVersion || !toVersion) return;
    setRunning(true); setError(''); setResult(null);
    try {
      const { data } = await API.get('/requirements/' + requirementId + '/ai-analysis', {
        params: { from_version: Number(fromVersion), to_version: Number(toVersion) },
      });
      setResult(data);
    } catch (e) {
      setError(getApiErrorMessage(e, 'AI analysis could not be completed.'));
    } finally {
      setRunning(false);
    }
  };

  const drift = result?.drift || {};
  const impact = result?.impact || {};
  const evidence = impact.component_evidence || {};
  const added = asList(drift.added_terms);
  const removed = asList(drift.removed_terms);
  const affected = asList(impact.affected_components);
  const tests = asList(impact.related_tests);
  const missingTerms = asList(impact.missing_test_terms);
  const hasRisk = impact.risk_score !== undefined && impact.risk_score !== null;

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">🤖 Impact Analysis &amp; AI Insights</h2>
      {!projectId && <p className="text-sm text-slate-400">Select a project to run AI analysis.</p>}
      {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg">{error}</div>}
      {loading && <p role="status" className="text-sm text-slate-400">Loading requirements...</p>}

      {projectId && !loading && requirements.length === 0 && (
        <p className="text-sm text-slate-400">No requirements found. Create a requirement and update it to get two versions.</p>
      )}

      {projectId && requirements.length > 0 && (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 space-y-4">
          <div className="flex flex-wrap items-end gap-3">
            <label className="text-xs text-slate-400">Requirement
              <select value={requirementId} onChange={(e) => setRequirementId(e.target.value)} className="block mt-1 w-64 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white">
                {requirements.map((r) => <option key={r.id} value={r.id}>{r.public_id || ('REQ-' + r.id)}: {r.title}</option>)}
              </select>
            </label>
            <label className="text-xs text-slate-400">From version
              <select value={fromVersion} onChange={(e) => setFromVersion(e.target.value)} className="block mt-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white">
                {versions.map((v) => <option key={v.version_number} value={v.version_number}>v{v.version_number}</option>)}
              </select>
            </label>
            <label className="text-xs text-slate-400">To version
              <select value={toVersion} onChange={(e) => setToVersion(e.target.value)} className="block mt-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white">
                {versions.map((v) => <option key={v.version_number} value={v.version_number}>v{v.version_number}</option>)}
              </select>
            </label>
            <button type="button" onClick={runAnalysis} disabled={running || !fromVersion || !toVersion || fromVersion === toVersion} className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-4 py-2 rounded-lg text-sm">
              {running ? 'Analyzing...' : 'Run AI Analysis'}
            </button>
          </div>
          {versions.length < 2 && <p className="text-xs text-slate-400">This requirement needs at least two versions. Edit it once in the Requirements page.</p>}
        </div>
      )}

      {result && (
        <div className="space-y-6">
          <div className="grid md:grid-cols-2 gap-4">
            <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
              <div className="text-xs font-semibold text-slate-400 uppercase mb-2">Old requirement (v{result.from_version})</div>
              <p className="text-sm text-slate-200">{result.old_requirement}</p>
            </div>
            <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
              <div className="text-xs font-semibold text-slate-400 uppercase mb-2">New requirement (v{result.to_version})</div>
              <p className="text-sm text-slate-200">{result.new_requirement}</p>
            </div>
          </div>

          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 space-y-3">
            <h3 className="text-lg font-semibold text-white">Requirement Drift</h3>
            <div>
              <div className="text-xs text-slate-400 mb-1">Added terms</div>
              {added.length ? added.map((t) => <Chip key={t} tone="green">+ {t}</Chip>) : <span className="text-sm text-slate-500">None</span>}
            </div>
            <div>
              <div className="text-xs text-slate-400 mb-1">Removed terms</div>
              {removed.length ? removed.map((t) => <Chip key={t} tone="red">- {t}</Chip>) : <span className="text-sm text-slate-500">None</span>}
            </div>
          </div>

          {hasRisk && (
            <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 flex items-center gap-4">
              <div>
                <div className="text-xs text-slate-400 uppercase">Risk score</div>
                <div className="text-3xl font-bold text-white">{impact.risk_score}</div>
              </div>
              <span className={'text-sm font-semibold px-3 py-1 rounded-full border ' + riskStyle(impact.risk_level)}>{impact.risk_level || 'Unknown'} risk</span>
            </div>
          )}

          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 space-y-3">
            <h3 className="text-lg font-semibold text-white">Affected Components</h3>
            {affected.length === 0 ? <p className="text-sm text-slate-400">No affected components were identified.</p> : (
              <ul className="space-y-3">
                {affected.map((name) => (
                  <li key={name} className="bg-slate-900 rounded-lg p-3">
                    <div className="text-sm font-semibold text-white">{name}</div>
                    <div className="text-xs text-slate-400 mt-1">
                      Matched terms: {asList(evidence[name]?.matched_terms).join(', ') || 'n/a'}
                      {evidence[name]?.semantic_similarity !== undefined && ' · semantic similarity ' + evidence[name].semantic_similarity}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 space-y-3">
            <h3 className="text-lg font-semibold text-white">Related Tests</h3>
            {tests.length ? tests.map((t) => <Chip key={t}>{t}</Chip>) : <p className="text-sm text-slate-400">No related tests were identified.</p>}
            {impact.missing_test !== undefined && (
              <p className={'text-sm ' + (impact.missing_test ? 'text-red-300' : 'text-emerald-300')}>
                {impact.missing_test ? 'Missing test coverage detected' + (missingTerms.length ? ' for: ' + missingTerms.join(', ') : '.') : 'No missing tests detected.'}
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}