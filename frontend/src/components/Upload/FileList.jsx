import { HiOutlineDocumentText, HiOutlineMusicalNote, HiOutlineFilm, HiOutlineTrash } from 'react-icons/hi2';

const icons = {
  pdf: HiOutlineDocumentText,
  audio: HiOutlineMusicalNote,
  video: HiOutlineFilm,
};

const statusColors = {
  ready: 'bg-emerald-500/20 text-emerald-400',
  processing: 'bg-amber-500/20 text-amber-400',
  error: 'bg-red-500/20 text-red-400',
};

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1048576).toFixed(1) + ' MB';
}

function formatDuration(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export default function FileList({ documents, selectedId, onSelect, onDelete }) {
  if (!documents.length) {
    return (
      <div className="text-center py-8 text-dark-500 text-sm">
        No documents yet. Upload one to get started.
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {documents.map((doc) => {
        const Icon = icons[doc.file_type] || HiOutlineDocumentText;
        const isSelected = doc.id === selectedId;

        return (
          <div
            key={doc.id}
            onClick={() => onSelect(doc)}
            className={`flex items-center gap-3 p-3 rounded-xl cursor-pointer transition-all duration-200
              ${isSelected ? 'bg-primary-500/10 border border-primary-500/30' : 'hover:bg-dark-800/50 border border-transparent'}`}
          >
            <div className={`p-2 rounded-lg ${isSelected ? 'bg-primary-500/20' : 'bg-dark-700/50'}`}>
              <Icon className={`w-5 h-5 ${isSelected ? 'text-primary-400' : 'text-dark-400'}`} />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">{doc.filename}</p>
              <div className="flex items-center gap-2 mt-0.5">
                <span className="text-xs text-dark-500">{formatSize(doc.file_size)}</span>
                {doc.duration && (
                  <span className="text-xs text-dark-500">{formatDuration(doc.duration)}</span>
                )}
                <span className={`text-xs px-1.5 py-0.5 rounded-full ${statusColors[doc.status] || ''}`}>
                  {doc.status}
                </span>
              </div>
            </div>
            <button
              onClick={(e) => { e.stopPropagation(); onDelete(doc.id); }}
              className="p-1.5 rounded-lg text-dark-500 hover:text-red-400 hover:bg-red-500/10 transition-colors"
            >
              <HiOutlineTrash className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
