import { useRef, useState, useEffect } from 'react';
import ReactPlayer from 'react-player';
import { HiOutlinePlay, HiOutlinePause } from 'react-icons/hi2';

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export default function MediaPlayer({ url, seekTimestamp, timestamps = [] }) {
  const playerRef = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    if (seekTimestamp !== null && seekTimestamp !== undefined && playerRef.current) {
      playerRef.current.seekTo(seekTimestamp, 'seconds');
      setPlaying(true);
    }
  }, [seekTimestamp]);

  const handleSeek = (time) => {
    if (playerRef.current) {
      playerRef.current.seekTo(time, 'seconds');
      setPlaying(true);
    }
  };

  if (!url) return null;

  return (
    <div className="space-y-3">
      {/* Player */}
      <div className="rounded-xl overflow-hidden bg-dark-900">
        <ReactPlayer
          ref={playerRef}
          url={url}
          playing={playing}
          controls={true}
          width="100%"
          height={url.match(/\.(mp3|wav|flac|ogg|m4a|aac)$/i) ? '60px' : '240px'}
          onProgress={({ playedSeconds }) => setCurrentTime(playedSeconds)}
          onDuration={setDuration}
          config={{
            file: {
              attributes: { crossOrigin: 'anonymous' },
            },
          }}
        />
      </div>

      {/* Timestamp navigation */}
      {timestamps.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-xs text-dark-400 font-medium uppercase tracking-wider">Segments</p>
          <div className="max-h-48 overflow-y-auto space-y-1">
            {timestamps.map((ts, i) => {
              const isActive = currentTime >= ts.start && currentTime < ts.end;
              return (
                <button
                  key={i}
                  onClick={() => handleSeek(ts.start)}
                  className={`w-full text-left flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-all duration-200
                    ${isActive
                      ? 'bg-primary-500/20 text-primary-300 border border-primary-500/30'
                      : 'hover:bg-dark-800/50 text-dark-300'
                    }`}
                >
                  <span className="text-xs font-mono text-dark-400 w-10 shrink-0">
                    {formatTime(ts.start)}
                  </span>
                  <span className="truncate">{ts.text}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
