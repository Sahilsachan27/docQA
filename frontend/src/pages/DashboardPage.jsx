import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { documentsAPI } from '../api/client';
import FileUpload from '../components/Upload/FileUpload';
import FileList from '../components/Upload/FileList';
import ChatWindow from '../components/Chat/ChatWindow';
import MediaPlayer from '../components/Player/MediaPlayer';
import SummaryPanel from '../components/Summary/SummaryPanel';
import toast from 'react-hot-toast';
import {
  HiOutlineArrowRightOnRectangle,
  HiOutlinePlus,
  HiOutlineXMark,
} from 'react-icons/hi2';

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [showUpload, setShowUpload] = useState(false);
  const [seekTimestamp, setSeekTimestamp] = useState(null);
  const [timestamps, setTimestamps] = useState([]);

  useEffect(() => {
    loadDocuments();
  }, []);

  useEffect(() => {
    if (selectedDoc && selectedDoc.file_type !== 'pdf') {
      loadTimestamps(selectedDoc.id);
    } else {
      setTimestamps([]);
    }
  }, [selectedDoc]);

  const loadDocuments = async () => {
    try {
      const { data } = await documentsAPI.list();
      setDocuments(data);
    } catch {
      toast.error('Failed to load documents');
    }
  };

  const loadTimestamps = async (docId) => {
    try {
      const { data } = await documentsAPI.timestamps(docId);
      setTimestamps(data.segments || []);
    } catch {
      setTimestamps([]);
    }
  };

  const handleUploadComplete = (doc) => {
    loadDocuments();
    setShowUpload(false);
  };

  const handleDelete = async (docId) => {
    if (!confirm('Delete this document?')) return;
    try {
      await documentsAPI.delete(docId);
      toast.success('Document deleted');
      if (selectedDoc?.id === docId) setSelectedDoc(null);
      loadDocuments();
    } catch {
      toast.error('Failed to delete');
    }
  };

  const handleTimestampClick = (time) => {
    setSeekTimestamp(time);
    // Reset after a tick so clicking the same timestamp again works
    setTimeout(() => setSeekTimestamp(null), 100);
  };

  const mediaUrl = selectedDoc && selectedDoc.file_type !== 'pdf'
    ? `http://localhost:8000/api/documents/media/${selectedDoc.saved_filename}`
    : null;

  return (
    <div className="h-screen flex flex-col">
      {/* Top bar */}
      <header className="glass-card border-b border-dark-700/50 rounded-none px-6 py-3 flex items-center justify-between shrink-0">
        <h1 className="text-lg font-bold gradient-text">DocQA</h1>
        <div className="flex items-center gap-4">
          <span className="text-sm text-dark-400">
            {user?.username}
          </span>
          <button onClick={logout} className="flex items-center gap-1.5 text-sm text-dark-400 hover:text-red-400 transition-colors">
            <HiOutlineArrowRightOnRectangle className="w-4 h-4" /> Logout
          </button>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden">
        {/* Left sidebar — Documents */}
        <aside className="w-80 border-r border-dark-700/50 flex flex-col shrink-0 bg-dark-900/50">
          <div className="p-4 border-b border-dark-700/50 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-dark-200">Documents</h2>
            <button
              onClick={() => setShowUpload(!showUpload)}
              className="p-1.5 rounded-lg text-dark-400 hover:text-primary-400 hover:bg-primary-500/10 transition-all"
            >
              {showUpload ? <HiOutlineXMark className="w-5 h-5" /> : <HiOutlinePlus className="w-5 h-5" />}
            </button>
          </div>

          {showUpload && (
            <div className="p-4 border-b border-dark-700/50">
              <FileUpload onUploadComplete={handleUploadComplete} />
            </div>
          )}

          <div className="flex-1 overflow-y-auto p-3">
            <FileList
              documents={documents}
              selectedId={selectedDoc?.id}
              onSelect={setSelectedDoc}
              onDelete={handleDelete}
            />
          </div>
        </aside>

        {/* Center — Chat */}
        <main className="flex-1 flex flex-col min-w-0">
          <ChatWindow
            documentId={selectedDoc?.id}
            onTimestampClick={handleTimestampClick}
          />
        </main>

        {/* Right sidebar — Player + Summary */}
        {selectedDoc && (
          <aside className="w-80 border-l border-dark-700/50 overflow-y-auto p-4 space-y-6 shrink-0 bg-dark-900/50">
            {/* Document info */}
            <div>
              <h3 className="text-sm font-medium text-dark-300 uppercase tracking-wider mb-2">Document</h3>
              <div className="glass-card p-3">
                <p className="text-sm font-medium truncate">{selectedDoc.filename}</p>
                <p className="text-xs text-dark-500 mt-1">
                  {selectedDoc.file_type} • {selectedDoc.status}
                </p>
              </div>
            </div>

            {/* Media Player */}
            {mediaUrl && (
              <MediaPlayer
                url={mediaUrl}
                seekTimestamp={seekTimestamp}
                timestamps={timestamps}
              />
            )}

            {/* Summary */}
            <SummaryPanel documentId={selectedDoc?.id} />
          </aside>
        )}
      </div>
    </div>
  );
}
