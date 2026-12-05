import React, { useEffect, useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

const priorities = ['low', 'medium', 'high', 'critical'];
const statuses = ['draft', 'approved', 'implemented', 'verified', 'deprecated'];

const labelFor = (value) => value ? value.charAt(0).toUpperCase() + value.slice(1) : '';

export default function RequirementsManagement({ projectId }) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('medium');
  const [status, setStatus] = useState('draft');
  const [changeNote, setChangeNote] = useState('');
  const [editingRequirement, setEditingRequirement] = useState(null);
  const [requirements, setRequirements] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loadingRequirementId, setLoadingRequirementId] = useState(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    let mounted = true;
    setRequirements([]);
    setEditingRequirement(null);
    setTitle('');
    setDescription('');
    setPriority('medium');
    setStatus('draft');
    setChangeNote('');
    setError('');
    setSuccess('');

    if (!projectId) {
      setLoading(false);
      return () => {
        mounted = false;
      };
    }

    setLoading(true);
    API.get('/projects/' + projectId + '/requirements')
      .then(({ data }) => {
        if (mounted) setRequirements(data);
      })
      .catch((requestError) => {
        if (mounted) setError(getApiErrorMessage(requestError, 'Could not load requirements.'));
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, [projectId]);

  const resetForm = () => {
    setTitle('');
    setDescription('');
    setPriority('medium');
    setStatus('draft');
    setChangeNote('');
    setEditingRequirement(null);
  };

  const handleEdit = async (requirement) => {
    setError('');
    setSuccess('');
    setLoadingRequirementId(requirement.id);

    try {
      const { data: versions } = await API.get('/requirements/' + requirement.id + '/versions');
      const currentVersion = versions.find(
        (version) => version.version_number === requirement.current_version_number
      );
      if (!currentVersion) {
        throw new Error('Could not find the current saved requirement version.');
      }
      setEditingRequirement(requirement);
      setTitle(requirement.title);
      setDescription(currentVersion.description);
      setPriority(requirement.priority);
      setStatus(requirement.status);
      setChangeNote('');
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Could not load the requirement for editing.'));
    } finally {
      setLoadingRequirementId(null);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!projectId) return;

    setError('');
    setSuccess('');
    setSaving(true);
    const payload = { title, description, priority, status };

    try {
      if (editingRequirement) {
        payload.change_note = changeNote;
        await API.patch('/requirements/' + editingRequirement.id, payload);
        setSuccess('Requirement ' + editingRequirement.public_id + ' updated as a new version.');
      } else {
        const { data: requirement } = await API.post(
          '/projects/' + projectId + '/requirements',
          payload
        );
        setSuccess('Requirement ' + requirement.public_id + ' created.');
      }

      const { data } = await API.get('/projects/' + projectId + '/requirements');
      setRequirements(data);
      resetForm();
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Could not save the requirement.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">?? Requirements Management</h2>
      {!projectId && (
        <div role="status" className="bg-slate-800 border border-slate-700 text-slate-300 text-sm p-4 rounded-lg">
          Select or create a project before managing requirements.
        </div>
      )}
      {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg">{error}</div>}
      {success && <div role="status" className="bg-emerald-500/20 border border-emerald-500/50 text-emerald-300 text-sm p-3 rounded-lg">{success}</div>}
      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-white mb-4">
            {editingRequirement ? 'Edit Requirement' : 'Add Requirement'}
          </h3>
          <form className="space-y-4" onSubmit={handleSubmit}>
            {editingRequirement && (
              <div className="text-xs text-slate-400">
                Editing backend ID {editingRequirement.public_id}; saving appends version {editingRequirement.current_version_number + 1}.
              </div>
            )}
            <div>
              <label htmlFor="requirement-title" className="block text-xs font-medium text-slate-300 mb-1">Title</label>
              <input
                id="requirement-title"
                type="text"
                required
                maxLength={240}
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                disabled={!projectId || saving || loadingRequirementId !== null}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
              />
            </div>
            <div>
              <label htmlFor="requirement-priority" className="block text-xs font-medium text-slate-300 mb-1">Priority</label>
              <select
                id="requirement-priority"
                value={priority}
                onChange={(event) => setPriority(event.target.value)}
                disabled={!projectId || saving || loadingRequirementId !== null}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
              >
                {priorities.map((value) => <option key={value} value={value}>{labelFor(value)}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="requirement-status" className="block text-xs font-medium text-slate-300 mb-1">Status</label>
              <select
                id="requirement-status"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
                disabled={!projectId || saving || loadingRequirementId !== null}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
              >
                {statuses.map((value) => <option key={value} value={value}>{labelFor(value)}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="requirement-description" className="block text-xs font-medium text-slate-300 mb-1">Description</label>
              <textarea
                id="requirement-description"
                rows="3"
                required
                maxLength={30000}
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                disabled={!projectId || saving || loadingRequirementId !== null}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
              />
            </div>
            {editingRequirement && (
              <div>
                <label htmlFor="requirement-change-note" className="block text-xs font-medium text-slate-300 mb-1">Change Note</label>
                <input
                  id="requirement-change-note"
                  type="text"
                  maxLength={500}
                  value={changeNote}
                  onChange={(event) => setChangeNote(event.target.value)}
                  disabled={saving || loadingRequirementId !== null}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
                />
              </div>
            )}
            <div className="flex gap-3">
              <button
                type="submit"
                disabled={!projectId || saving || loadingRequirementId !== null}
                className="bg-blue-600 hover:bg-blue-500 disabled:opacity-60 text-white px-4 py-2 rounded-lg font-medium"
              >
                {saving ? 'Saving...' : editingRequirement ? 'Save New Version' : 'Save Requirement'}
              </button>
              {editingRequirement && (
                <button type="button" onClick={resetForm} disabled={saving || loadingRequirementId !== null} className="text-slate-300 hover:text-white px-3 py-2">
                  Cancel
                </button>
              )}
            </div>
          </form>
        </div>

        <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Requirements List</h3>
          {loading && <p className="text-sm text-slate-400">Loading requirements...</p>}
          {!loading && projectId && requirements.length === 0 && (
            <p className="text-sm text-slate-400">No requirements in this project yet.</p>
          )}
          {!loading && requirements.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-slate-900 text-slate-400 uppercase text-xs">
                  <tr>
                    <th className="p-3">ID</th>
                    <th className="p-3">Title</th>
                    <th className="p-3">Priority</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Version</th>
                    <th className="p-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-700/50">
                  {requirements.map((requirement) => (
                    <tr key={requirement.id}>
                      <td className="p-3 font-mono text-blue-400">{requirement.public_id}</td>
                      <td className="p-3">{requirement.title}</td>
                      <td className="p-3">
                        <span className="px-2 py-0.5 rounded text-xs bg-slate-700 text-slate-200">{labelFor(requirement.priority)}</span>
                      </td>
                      <td className="p-3">{labelFor(requirement.status)}</td>
                      <td className="p-3">v{requirement.current_version_number}</td>
                      <td className="p-3">
                        <button
                          type="button"
                          onClick={() => handleEdit(requirement)}
                          disabled={saving || loadingRequirementId !== null}
                          className="text-blue-400 hover:text-blue-300"
                        >
                          {loadingRequirementId === requirement.id ? 'Loading...' : 'Edit'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
