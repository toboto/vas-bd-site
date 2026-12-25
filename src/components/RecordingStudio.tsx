"use client";

import { useEffect, useRef, useState } from "react";
import {
  AudioLines,
  Check,
  Headphones,
  LoaderCircle,
  Pause,
  Play,
  RotateCcw,
  Search,
  SkipBack,
  SkipForward,
  Volume2,
  VolumeX,
} from "lucide-react";
import recordings from "../data/recordings.json";

const categories = ["全部", ...Array.from(new Set(recordings.map((item) => item.category)))];
function filterRecordings(category: string, query: string) {
  const term = query.trim().toLowerCase();
  return recordings.filter(
    (item) =>
      (category === "全部" || item.category === category) &&
      `${item.title} ${item.category} ${item.description}`.toLowerCase().includes(term),
  );
}
const iconProps = { strokeWidth: 1.5, className: "studio-icon stroke-[1.5]", "aria-hidden": true as const };
const motion = "transition-all duration-200";
const formatTime = (seconds: number) => {
  const whole = Math.max(0, Math.floor(Number.isFinite(seconds) ? seconds : 0));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
};

export default function RecordingStudio() {
  const [selectedId, setSelectedId] = useState(recordings[0].id);
  const [category, setCategory] = useState("全部");
  const [query, setQuery] = useState("");
  const [playing, setPlaying] = useState(false);
  const [loading, setLoading] = useState(false);
  const [ended, setEnded] = useState(false);
  const [error, setError] = useState("");
  const [position, setPosition] = useState(0);
  const [mediaDuration, setMediaDuration] = useState(0);
  const [rate, setRate] = useState(1);
  const [volume, setVolume] = useState(0.8);
  const [muted, setMuted] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);
  const playerRef = useRef<HTMLDivElement>(null);
  const requestRef = useRef(0);
  const playlist = filterRecordings(category, query);
  const selected = playlist.find((item) => item.id === selectedId) ?? playlist[0];
  const trackId = selected?.id;
  const activeIndex = playlist.indexOf(selected);
  const duration = mediaDuration || selected?.duration || 0;
  const progress = duration > 0 ? position / duration : 0;

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    setPlaying(false);
    setLoading(false);
    setEnded(false);
    setError("");
    setPosition(0);
    setMediaDuration(0);
    return () => {
      requestRef.current += 1;
      audio.pause();
    };
  }, [trackId]);

  useEffect(() => {
    if (audioRef.current) audioRef.current.playbackRate = rate;
  }, [rate, trackId]);
  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.volume = volume;
      audioRef.current.muted = muted;
    }
  }, [volume, muted, trackId]);

  const choose = (id: string) => {
    if (id === trackId) return;
    requestRef.current += 1;
    audioRef.current?.pause();
    setSelectedId(id);
  };
  const applyFilters = (nextCategory: string, nextQuery: string) => {
    const matches = filterRecordings(nextCategory, nextQuery);
    if (matches.length && !matches.some((item) => item.id === selectedId)) {
      choose(matches[0].id);
    }
    setCategory(nextCategory);
    setQuery(nextQuery);
  };
  const seek = (value: number) => {
    const audio = audioRef.current;
    if (!audio || !Number.isFinite(audio.duration)) return;
    const next = Math.max(0, Math.min(audio.duration, value));
    audio.currentTime = next;
    setPosition(next);
    if (next < audio.duration) setEnded(false);
  };
  const togglePlayback = async () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (!audio.paused) {
      audio.pause();
      return;
    }
    setError("");
    if (audio.ended) {
      audio.currentTime = 0;
      setPosition(0);
    }
    if (audio.error) audio.load();
    setEnded(false);
    setLoading(true);
    const request = ++requestRef.current;
    try {
      await audio.play();
      if (request === requestRef.current) setLoading(false);
    } catch (caught) {
      if (request !== requestRef.current || (caught instanceof DOMException && caught.name === "AbortError"))
        return;
      setLoading(false);
      setPlaying(false);
      setError("暂时无法播放，请检查网络后重试。");
    }
  };
  const status = error
    ? "播放异常"
    : loading
      ? "正在加载"
      : playing
        ? "正在播放"
        : ended
          ? "播放结束"
          : position > 0
            ? "已暂停"
            : "点击播放，聆听原始录音";

  return (
    <div className="studio-root">
      <div className="studio-controls">
        <div className="studio-filters" role="group" aria-label="按录音场景筛选">
          {categories.map((item) => (
            <button
              key={item}
              type="button"
              aria-pressed={category === item}
              onClick={() => applyFilters(item, query)}
              className={`studio-filter rounded-lg ${motion}${category === item ? " active" : ""}`}
            >
              {item}
            </button>
          ))}
        </div>
        <label className="studio-search rounded-lg">
          <Search {...iconProps} />
          <input
            aria-label="搜索录音场景"
            type="search"
            value={query}
            onChange={(event) => applyFilters(category, event.target.value)}
            placeholder="搜索录音场景"
            className={motion}
          />
        </label>
      </div>
      <div className="studio-layout">
        <div className="studio-list" aria-label="录音列表">
          <div className="studio-list-heading">
            <span>场景录音</span>
            <span aria-live="polite">{playlist.length} 段</span>
          </div>
          {playlist.length ? (
            playlist.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  choose(item.id);
                  if (window.matchMedia("(max-width: 760px)").matches) {
                    playerRef.current?.scrollIntoView({ block: "nearest" });
                  }
                }}
                aria-pressed={selected.id === item.id}
                className={`studio-track rounded-xl ${motion}${selected.id === item.id ? " active" : ""}`}
              >
                <span className="studio-track-icon rounded-lg">
                  {selected.id === item.id && playing ? (
                    <AudioLines {...iconProps} />
                  ) : (
                    <Headphones {...iconProps} />
                  )}
                </span>
                <span className="studio-track-copy">
                  <strong>{item.title}</strong>
                  <span>
                    {item.category} · {formatTime(item.duration)}
                  </span>
                </span>
                {selected.id === item.id && <Check {...iconProps} />}
              </button>
            ))
          ) : (
            <div className="studio-empty rounded-xl">
              <Search {...iconProps} />
              <p>没有找到匹配的录音</p>
              <button
                type="button"
                className={`studio-reset ${motion}`}
                onClick={() => applyFilters("全部", "")}
              >
                查看全部场景
              </button>
            </div>
          )}
        </div>
        {selected && (
          <div ref={playerRef} className="studio-player rounded-xl" aria-label="录音播放器">
            <audio
              key={trackId}
              ref={audioRef}
              src={selected.src}
              preload="metadata"
              onTimeUpdate={(event) => setPosition(event.currentTarget.currentTime)}
              onLoadedMetadata={(event) => {
                const value = event.currentTarget.duration;
                if (Number.isFinite(value)) setMediaDuration(value);
                event.currentTarget.playbackRate = rate;
              }}
              onPlay={() => {
                setPlaying(true);
                setEnded(false);
                setError("");
              }}
              onPlaying={() => {
                setLoading(false);
                setPlaying(true);
              }}
              onPause={() => {
                setPlaying(false);
                setLoading(false);
              }}
              onWaiting={() => setLoading(true)}
              onCanPlay={() => setLoading(false)}
              onEnded={() => {
                setPlaying(false);
                setLoading(false);
                setEnded(true);
              }}
              onError={() => {
                setPlaying(false);
                setLoading(false);
                setError("录音加载失败，请检查网络后重试。");
              }}
            />
            <div className="studio-player-top">
              <span className="studio-category rounded-lg">
                <Headphones {...iconProps} />
                {selected.category}
              </span>
              <span className="studio-original">原始录音</span>
            </div>
            <h3 className="studio-title">{selected.title}</h3>
            <p className="studio-description">{selected.description}</p>
            <div
              className="studio-waveform"
              role="slider"
              tabIndex={0}
              aria-label="录音播放进度，使用左右方向键调整"
              aria-valuemin={0}
              aria-valuemax={Math.ceil(duration)}
              aria-valuenow={Math.floor(position)}
              aria-valuetext={`${formatTime(position)}，共 ${formatTime(duration)}`}
              onClick={(event) => {
                const bounds = event.currentTarget.getBoundingClientRect();
                seek(((event.clientX - bounds.left) / bounds.width) * duration);
              }}
              onKeyDown={(event) => {
                if (["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) {
                  event.preventDefault();
                  seek(
                    event.key === "Home"
                      ? 0
                      : event.key === "End"
                        ? duration
                        : position + (event.key === "ArrowRight" ? 5 : -5),
                  );
                }
              }}
            >
              {selected.waveform.map((height, index) => (
                <span
                  key={index}
                  className={`studio-bar${index / selected.waveform.length < progress ? " played" : ""}`}
                  style={{ height: `${Math.max(8, height * 100)}%` }}
                />
              ))}
            </div>
            <div className="studio-timeline">
              <time>{formatTime(position)}</time>
              <input
                aria-label="调整录音播放位置"
                type="range"
                min={0}
                max={duration}
                step={0.1}
                value={Math.min(position, duration)}
                onChange={(event) => seek(Number(event.target.value))}
                className={`studio-range ${motion}`}
              />
              <time>{formatTime(duration)}</time>
            </div>
            <div className="studio-transport">
              <button
                type="button"
                className={`studio-icon-button rounded-lg ${motion}`}
                disabled={activeIndex <= 0}
                onClick={() => choose(playlist[activeIndex - 1].id)}
                aria-label="上一段录音"
              >
                <SkipBack {...iconProps} />
              </button>
              <button
                type="button"
                onClick={togglePlayback}
                className={`studio-play rounded-xl ${motion}`}
                aria-label={playing ? "暂停录音" : ended ? "重新播放录音" : "播放录音"}
              >
                {loading ? (
                  <LoaderCircle {...iconProps} className="studio-icon studio-spinner stroke-[1.5]" />
                ) : playing ? (
                  <Pause {...iconProps} />
                ) : ended ? (
                  <RotateCcw {...iconProps} />
                ) : (
                  <Play {...iconProps} />
                )}
                <span>{loading ? "加载中" : playing ? "暂停播放" : ended ? "重新播放" : "播放录音"}</span>
              </button>
              <button
                type="button"
                className={`studio-icon-button rounded-lg ${motion}`}
                disabled={activeIndex >= playlist.length - 1}
                onClick={() => choose(playlist[activeIndex + 1].id)}
                aria-label="下一段录音"
              >
                <SkipForward {...iconProps} />
              </button>
            </div>
            <div className="studio-options">
              <label className="studio-speed">
                播放速度
                <select
                  aria-label="播放速度"
                  value={rate}
                  className={`rounded-lg ${motion}`}
                  onChange={(event) => setRate(Number(event.target.value))}
                >
                  {[0.75, 1, 1.25, 1.5, 2].map((value) => (
                    <option key={value} value={value}>
                      {value}×
                    </option>
                  ))}
                </select>
              </label>
              <div className="studio-volume">
                <button
                  type="button"
                  className={`studio-icon-button rounded-lg ${motion}`}
                  aria-label={muted ? "取消静音" : "静音"}
                  aria-pressed={muted}
                  onClick={() => setMuted(!muted)}
                >
                  {muted || volume === 0 ? <VolumeX {...iconProps} /> : <Volume2 {...iconProps} />}
                </button>
                <input
                  aria-label="音量"
                  type="range"
                  min={0}
                  max={1}
                  step={0.01}
                  value={muted ? 0 : volume}
                  onChange={(event) => {
                    setVolume(Number(event.target.value));
                    setMuted(false);
                  }}
                  className={`studio-range ${motion}`}
                />
              </div>
            </div>
            <p className={`studio-caption${error ? " studio-error" : ""}`} role="status" aria-live="polite">
              {status}
            </p>
            {error && (
              <button type="button" className={`studio-retry rounded-lg ${motion}`} onClick={togglePlayback}>
                <RotateCcw {...iconProps} />
                重试播放
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
