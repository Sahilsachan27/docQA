import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { HiOutlineCloudArrowUp, HiOutlineDocumentText, HiOutlineMusicalNote, HiOutlineFilm } from 'react-icons/hi2';
import toast from 'react-hot-toast';
import { documentsAPI } from '../../api/client';

const fileIcons = {
  pdf: HiOutlineDocumentText,
  audio: HiOutlineMusicalNote,
  video: HiOutlineFilm,
};

export default function FileUpload({ onUploadComplete }) {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);

  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return;
    const file = acceptedFiles[0];
    setUploading(true);
    setProgress(0);

    try {
      const { data } = await documentsAPI.upload(file, (e) => {
        setProgress(Math.round((e.loaded * 100) / e.total));
      });
      toast.success(`${data.filename} uploaded successfully!`);
      onUploadComplete?.(data);
    } catch (err) {
      const msg = err.response?.data?.file?.[0] || err.response?.data?.error || 'Upload failed';
      toast.error(msg);
    } finally {
      setUploading(false);
      setProgress(0);
    }
  }, [onUploadComplete]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'audio/*': ['.mp3', '.wav', '.flac', '.ogg', '.m4a'],
      'video/*': ['.mp4', '.mkv', '.avi', '.mov', '.webm'],
    },
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <div
      {...getRootProps()}
      className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-300
        ${isDragActive ? 'border-primary-500 bg-primary-500/10' : 'border-dark-600/50 hover:border-dark-500/50 hover:bg-dark-800/30'}
        ${uploading ? 'opacity-60 pointer-events-none' : ''}`}
    >
      <input {...getInputProps()} />

      {uploading ? (
        <div className="space-y-3">
          <div className="w-12 h-12 mx-auto rounded-full border-4 border-dark-600 border-t-primary-500 animate-spin" />
          <p className="text-dark-300 text-sm">Processing file... {progress}%</p>
          <div className="w-full bg-dark-700 rounded-full h-2 max-w-xs mx-auto">
            <div className="bg-primary-500 h-2 rounded-full transition-all duration-300" style={{ width: `${progress}%` }} />
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <HiOutlineCloudArrowUp className="w-12 h-12 mx-auto text-dark-400" />
          <div>
            <p className="text-dark-200 font-medium">
              {isDragActive ? 'Drop your file here' : 'Drag & drop a file here'}
            </p>
            <p className="text-dark-500 text-sm mt-1">or click to browse</p>
          </div>
          <div className="flex gap-3 justify-center text-dark-500 text-xs">
            <span className="flex items-center gap-1"><HiOutlineDocumentText /> PDF</span>
            <span className="flex items-center gap-1"><HiOutlineMusicalNote /> Audio</span>
            <span className="flex items-center gap-1"><HiOutlineFilm /> Video</span>
          </div>
        </div>
      )}
    </div>
  );
}
