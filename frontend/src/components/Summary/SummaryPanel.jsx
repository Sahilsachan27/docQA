import { useState, useEffect } from 'react';
import { HiOutlineSparkles } from 'react-icons/hi2';
import ReactMarkdown from 'react-markdown';
import { documentsAPI } from '../../api/client';
import toast from 'react-hot-toast';

export default function SummaryPanel({ documentId }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setSummary(null);
  }, [documentId]);

  const generateSummary = async () => {
    if (!documentId) return;
    setLoading(true);
    try {
      const { data } = await documentsAPI.summary(documentId);
      setSummary(data.summary);
    } catch (err) {
      toast.error('Failed to generate summary');
    } finally {
      setLoading(false);
    }
  };

  if (!documentId) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium text-dark-300 uppercase tracking-wider flex items-center gap-2">
          <HiOutlineSparkles className="w-4 h-4 text-primary-400" /> Summary
        </h3>
        {!summary && !loading && (
          <button onClick={generateSummary} className="text-xs text-primary-400 hover:text-primary-300 transition-colors">
            Generate
          </button>
        )}
      </div>

      {loading ? (
        <div className="glass-card p-4 space-y-2">
          <div className="h-3 bg-dark-700 rounded-full animate-pulse w-full" />
          <div className="h-3 bg-dark-700 rounded-full animate-pulse w-4/5" />
          <div className="h-3 bg-dark-700 rounded-full animate-pulse w-3/5" />
          <div className="h-3 bg-dark-700 rounded-full animate-pulse w-4/5" />
          <p className="text-xs text-dark-500 pt-1">Generating summary...</p>
        </div>
      ) : summary ? (
        <div className="glass-card p-4 text-sm text-dark-200 prose prose-invert prose-sm max-w-none max-h-64 overflow-y-auto">
          <ReactMarkdown>{summary}</ReactMarkdown>
        </div>
      ) : (
        <div className="glass-card p-4 text-center text-dark-500 text-sm">
          Click "Generate" to create an AI summary
        </div>
      )}
    </div>
  );
}
