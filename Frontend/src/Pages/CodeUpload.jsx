import React, { useEffect, useRef, useState } from 'react';
import API, { getApiErrorMessage } from '../Api/axios';

export default function CodeUpload({ projectId, onSnapshotUploaded }) {
  const [sourceFile, setSourceFile] = useState(null);
  const [testFile, setTestFile] = useState(null);
  const [uploadingKind, setUploadingKind] = useState('');
  const [sourceResult, setSourceResult] = useState(null);
  const [testResult, setTestResult] = useState(null);
  const [error, setError] = useState('');
  const sourceInput = useRef(null);
  const testInput = useRef(null);

  useEffect(() => {
    setSourceFile(null);
    setTestFile(null);
    setSourceResult(null);
    setTestResult(null);
    setError('');
    if (sourceInput.current) sourceInput.current.value = '';
    if (testInput.current) testInput.current.value = '';
  }, [projectId]);

  const handleUpload = async (kind) => {
    const file = kind === 'source' ? sourceFile : testFile;
    if (!projectId) {
      setError('Select a project before uploading files.');
      return;
    }
    if (!file) {
      setError('Choose a ' + (kind === 'source' ? 'source' : 'test') + ' file first.');
      return;
    }

    setError('');
    setUploadingKind(kind);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const route = kind === 'source' ? 'source-uploads' : 'test-uploads';
      const { data: snapshot } = await API.post(
        '/projects/' + projectId + '/' + route,
        formData
      );
      onSnapshotUploaded(kind, snapshot);
      if (kind === 'source') {
        setSourceResult(snapshot);
        setSourceFile(null);
        if (sourceInput.current) sourceInput.current.value = '';
      } else {
        setTestResult(snapshot);
        setTestFile(null);
        if (testInput.current) testInput.current.value = '';
      }
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, 'Upload failed. Check the file type and size.'));
    } finally {
      setUploadingKind('');
    }
  };

  const renderResult = (label, result) => result && (
    <div role="status" className="bg-emerald-500/10 border border-emerald-500/30 rounded-lg p-3 text-sm text-emerald-300">
      {label} uploaded: {result.original_filename} · snapshot #{result.id} · {result.file_count} file(s)
      {label === 'Source' && ' · ' + result.component_count + ' components · ' + result.dependency_count + ' dependencies'}
      {label === 'Tests' && ' · ' + result.test_case_count + ' detected test candidate(s)'}
    </div>
  );

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">📤 Python Source Code &amp; Test Ingestion</h2>
      {!projectId && (
        <div role="status" className="bg-slate-800 border border-slate-700 text-slate-300 text-sm p-4 rounded-lg">
          Select or create a project before uploading files.
        </div>
      )}
      {error && <div role="alert" className="bg-red-500/20 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg">{error}</div>}
      <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 space-y-6">
        <div>
          <label htmlFor="source-upload" className="block text-sm font-medium text-slate-300 mb-2">Upload Python Source (.py or .zip)</label>
          <input
            ref={sourceInput}
            id="source-upload"
            type="file"
            accept=".py,.zip"
            disabled={!projectId || Boolean(uploadingKind)}
            onChange={(event) => { setSourceFile(event.target.files?.[0] || null); setError(''); }}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2.5 text-slate-300 file:mr-4 file:py-1 file:px-3 file:rounded-md file:border-0 file:bg-blue-600 file:text-white hover:file:bg-blue-500 cursor-pointer"
          />
          <button
            type="button"
            onClick={() => handleUpload('source')}
            disabled={!projectId || !sourceFile || Boolean(uploadingKind)}
            className="mt-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-60 text-white font-medium px-5 py-2 rounded-lg"
          >
            {uploadingKind === 'source' ? 'Uploading source...' : 'Upload Source'}
          </button>
        </div>
        <div>
          <label htmlFor="test-upload" className="block text-sm font-medium text-slate-300 mb-2">Upload Python Test File (.py or .zip)</label>
          <input
            ref={testInput}
            id="test-upload"
            type="file"
            accept=".py,.zip"
            disabled={!projectId || Boolean(uploadingKind)}
            onChange={(event) => { setTestFile(event.target.files?.[0] || null); setError(''); }}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2.5 text-slate-300 file:mr-4 file:py-1 file:px-3 file:rounded-md file:border-0 file:bg-emerald-600 file:text-white hover:file:bg-emerald-500 cursor-pointer"
          />
          <button
            type="button"
            onClick={() => handleUpload('tests')}
            disabled={!projectId || !testFile || Boolean(uploadingKind)}
            className="mt-3 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-60 text-white font-medium px-5 py-2 rounded-lg"
          >
            {uploadingKind === 'tests' ? 'Uploading tests...' : 'Upload Tests'}
          </button>
        </div>
        {renderResult('Source', sourceResult)}
        {renderResult('Tests', testResult)}
        <p className="text-xs text-slate-400">
          The backend accepts Python source files and ZIP archives within its configured size limits. Uploaded code and test candidates are parsed as static text; tests are not executed.
        </p>
      </div>
    </div>
  );
}
