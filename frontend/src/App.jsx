import { useCallback, useEffect, useRef, useState } from 'react';
import { Aperture, ArrowDownToLine, Check, Cloud, ImagePlus, Images, LayoutGrid, LoaderCircle,
  LogIn, LogOut, Pencil, Plus, Search, ShieldCheck, Trash2, Upload, X } from 'lucide-react';
import { api, mediaUrl, uploadPhoto } from './api';
import { configurationError, localMode, restoreAccount, signIn, signOut } from './auth';
import { analyticsAvailable, enableAnalytics, trackUpload } from './analytics';

const allowedTypes = ['image/jpeg', 'image/png', 'image/webp'];
const formatSize = (bytes) => bytes < 1024 * 1024 ? `${Math.round(bytes / 1024)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
const formatDate = (date) => new Date(date).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });

function Modal({ title, children, onClose, className = '' }) {
  const ref = useRef(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    const previous = document.activeElement;
    ref.current?.focus();
    function keydown(event) {
      if (event.key === 'Escape') closeRef.current();
      if (event.key === 'Tab') {
        const elements = [...ref.current.querySelectorAll('button:not(:disabled), input:not(:disabled), a[href], [tabindex="0"]')];
        const first = elements[0];
        const last = elements.at(-1);
        if (!first) { event.preventDefault(); return; }
        if (event.shiftKey && (document.activeElement === first || document.activeElement === ref.current)) {
          event.preventDefault(); last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault(); first.focus();
        }
      }
    }
    document.addEventListener('keydown', keydown);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => { document.removeEventListener('keydown', keydown); document.body.style.overflow = overflow; previous?.focus(); };
  }, []);
  return <div className="modal-backdrop" onClick={(event) => event.target === event.currentTarget && onClose()}>
    <section className={`modal ${className}`} role="dialog" aria-modal="true" aria-labelledby="modal-title" tabIndex={-1} ref={ref}>
      <div className="modal-heading"><h2 id="modal-title">{title}</h2><button className="icon-button" aria-label="Close dialog" onClick={onClose}><X size={20} /></button></div>
      {children}
    </section>
  </div>;
}

function UploadDialog({ onClose, onUploaded, initialFile }) {
  const [file, setFile] = useState(initialFile || null);
  const [title, setTitle] = useState(initialFile?.name.replace(/\.[^.]+$/, '') || '');
  const [preview, setPreview] = useState('');
  const [progress, setProgress] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const input = useRef(null);
  useEffect(() => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  function choose(next) {
    if (!next) return;
    if (!allowedTypes.includes(next.type)) { setError('Choose a JPEG, PNG or WebP image.'); return; }
    if (next.size > 5 * 1024 * 1024 || next.size === 0) { setError('Choose an image between 1 byte and 5 MB.'); return; }
    setFile(next); setTitle(next.name.replace(/\.[^.]+$/, '')); setError('');
  }
  async function submit(event) {
    event.preventDefault();
    if (!file || !title.trim()) return;
    if (!allowedTypes.includes(file.type) || !file.size || file.size > 5 * 1024 * 1024) {
      setError('Choose a JPEG, PNG or WebP image of 5 MB or less.'); return;
    }
    setBusy(true); setError('');
    try {
      await uploadPhoto(file, title.trim(), setProgress);
      trackUpload(file);
      onUploaded();
    } catch (failure) { setError(failure.message); setBusy(false); }
  }
  return <Modal title="Add a little light." onClose={() => !busy && onClose()}>
    <p className="modal-description">Upload a photograph. We’ll take care of the preview.</p>
    <form onSubmit={submit}>
      <button type="button" className={`dropzone ${file ? 'has-preview' : ''}`} disabled={busy}
        onClick={() => input.current.click()} onDragOver={(event) => event.preventDefault()}
        onDrop={(event) => { event.preventDefault(); if (!busy) choose(event.dataTransfer.files[0]); }}>
        {file ? <><img src={preview || undefined} alt="Selected photograph preview" /><span className="replace-file">Choose another photo</span></>
          : <><div className="upload-symbol"><ImagePlus size={30} /></div><strong>Drop your photo here</strong><span>or click to browse · JPEG, PNG, WebP · Max 5 MB</span></>}
      </button>
      <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={(event) => choose(event.target.files[0])} />
      <label className="field-label" htmlFor="photo-title">Photo title</label>
      <input id="photo-title" className="text-input" placeholder="A moment worth keeping" value={title} maxLength={100} disabled={busy} required onChange={(event) => setTitle(event.target.value)} />
      {file && <p className="file-caption">{file.name} <span>{formatSize(file.size)}</span></p>}
      {error && <div className="inline-error" role="alert">{error}</div>}
      {busy && <div className="upload-progress" role="progressbar" aria-label="Uploading photo" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress}><div style={{ width: `${progress}%` }} /></div>}
      <div className="modal-footer"><span><ShieldCheck size={15} /> Only visible to you</span><button className="button primary" disabled={!file || !title.trim() || busy}>{busy ? <><LoaderCircle size={17} className="spin" /> Uploading {progress}%</> : <><Upload size={17} /> Upload photo</>}</button></div>
    </form>
  </Modal>;
}

function PhotoDialog({ photo, onClose, onChanged }) {
  const [title, setTitle] = useState(photo.title);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);
  async function save(event) {
    event.preventDefault(); setBusy(true); setError('');
    try { await api(`/api/photos/${photo.id}`, { method: 'PATCH', body: JSON.stringify({ title: title.trim() }) }); onChanged('Photo title updated.'); }
    catch (failure) { setError(failure.message); setBusy(false); }
  }
  async function remove() {
    setBusy(true); setError('');
    try { await api(`/api/photos/${photo.id}`, { method: 'DELETE' }); onChanged('Photo deleted.'); }
    catch (failure) { setError(failure.message); setBusy(false); }
  }
  return <Modal title="Your photograph" className="photo-dialog" onClose={() => !busy && onClose()}>
    {photo.status === 'ready' ? <a className="large-preview" href={mediaUrl(photo.original_url)} target="_blank" rel="noreferrer"><img src={mediaUrl(photo.thumbnail_url)} alt={photo.title} /></a>
      : <div className="unavailable-preview"><Images size={36} /><p>{photo.error || 'Your thumbnail is being prepared.'}</p></div>}
    <form onSubmit={save}><label className="field-label" htmlFor="rename-title">Photo title</label><div className="rename-row"><input id="rename-title" className="text-input" value={title} onChange={(event) => setTitle(event.target.value)} maxLength={100} required disabled={busy} /><button className="button secondary" disabled={busy || !title.trim() || title.trim() === photo.title}><Check size={17} /> Save</button></div></form>
    <p className="photo-details">{formatDate(photo.created_at)} · {formatSize(photo.size)}{photo.width ? ` · ${photo.width} × ${photo.height}` : ''}</p>
    {error && <p className="inline-error" role="alert">{error}</p>}
    <div className="photo-actions">
      {confirmDelete ? <div className="delete-confirm"><span>Delete this photo?</span><button className="button danger" disabled={busy} onClick={remove}>Delete</button><button className="button secondary" disabled={busy} onClick={() => setConfirmDelete(false)}>Keep it</button></div>
        : <button className="button subtle danger-text" disabled={busy} onClick={() => setConfirmDelete(true)}><Trash2 size={16} /> Delete photo</button>}
      {photo.status === 'ready' && !confirmDelete && <a className="button secondary" href={mediaUrl(photo.original_url)} target="_blank" rel="noreferrer"><ArrowDownToLine size={16} /> Open original</a>}
    </div>
  </Modal>;
}

export default function App() {
  const [account, setAccount] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [photos, setPhotos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(configurationError);
  const [notice, setNotice] = useState('');
  const [uploadOpen, setUploadOpen] = useState(false);
  const [selected, setSelected] = useState(null);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const [sort, setSort] = useState('newest');
  const [analyticsConsent, setAnalyticsConsent] = useState(() => localStorage.getItem('luma-analytics'));
  const [aboutOpen, setAboutOpen] = useState(false);
  const refreshRunning = useRef(false);

  useEffect(() => { if (analyticsConsent === 'yes') enableAnalytics(); }, [analyticsConsent]);
  useEffect(() => {
    if (configurationError) { setAuthLoading(false); return; }
    restoreAccount().then(setAccount).catch((failure) => setError(failure.message)).finally(() => setAuthLoading(false));
  }, []);
  const refresh = useCallback(async (initial = false) => {
    if (refreshRunning.current) return;
    refreshRunning.current = true;
    if (initial) setLoading(true);
    try {
      const result = await api('/api/photos');
      setPhotos(result.photos); setError('');
    } catch (failure) { setError(failure.message); }
    finally { setLoading(false); refreshRunning.current = false; }
  }, []);
  useEffect(() => { if (account) refresh(true); }, [account, refresh]);
  const processing = photos.filter((photo) => ['pending', 'processing'].includes(photo.status));
  useEffect(() => {
    if (!account) return;
    // Refresh expiring signed URLs even when no upload is in progress.
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') refresh();
    }, processing.length ? 4000 : 240000);
    const onVisible = () => { if (document.visibilityState === 'visible') refresh(); };
    document.addEventListener('visibilitychange', onVisible);
    return () => { clearInterval(timer); document.removeEventListener('visibilitychange', onVisible); };
  }, [account, processing.length, refresh]);
  useEffect(() => { if (!notice) return; const timer = setTimeout(() => setNotice(''), 4500); return () => clearTimeout(timer); }, [notice]);

  async function login() {
    setAuthLoading(true); setError('');
    try { setAccount(await signIn()); } catch (failure) { setError(failure.message); }
    finally { setAuthLoading(false); }
  }
  async function logout() {
    try { await signOut(); setAccount(null); setPhotos([]); } catch (failure) { setError(failure.message); }
  }
  function consent(value) { localStorage.setItem('luma-analytics', value); setAnalyticsConsent(value); }
  function changed(message) { setSelected(null); setUploadOpen(false); setNotice(message); refresh(); }

  const visible = photos.filter((photo) => photo.title.toLowerCase().includes(search.toLowerCase())
    && (filter === 'all' || (filter === 'ready' ? photo.status === 'ready' : ['pending', 'processing'].includes(photo.status))));
  visible.sort((a, b) => sort === 'title' ? a.title.localeCompare(b.title) : sort === 'oldest' ? a.created_at.localeCompare(b.created_at) : b.created_at.localeCompare(a.created_at));
  const ready = photos.filter((photo) => photo.status === 'ready').length;
  const totalBytes = photos.reduce((sum, photo) => sum + photo.size, 0);

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="/" aria-label="Luma Gallery home"><div className="brand-symbol"><Aperture size={27} strokeWidth={1.7} /></div><span>luma<span className="brand-dot">.</span><small>YOUR PRIVATE GALLERY</small></span></a>
      <div className="sidebar-label">WORKSPACE</div>
      <nav aria-label="Main navigation"><button className="nav-item active" onClick={() => { setFilter('all'); setSearch(''); }}><LayoutGrid size={19} /> My gallery <span>{photos.length}</span></button><button className="nav-item" onClick={() => setAboutOpen(true)}><Cloud size={19} /> Behind the gallery</button></nav>
      <div className="sidebar-note"><div className="note-icon"><ShieldCheck size={23} /></div><h3>Your moments. Yours only.</h3><p>Private storage and personal access. A little space for the things you see.</p><div className="provider-pills"><span>AWS</span><span>Google Cloud</span></div></div>
      <div className="account"><div className="avatar">{account?.name?.[0]?.toUpperCase() || 'L'}</div><div><strong>{account?.name || 'Welcome to Luma'}</strong><small>{localMode ? 'Local development' : account ? 'Microsoft account' : 'Sign in to begin'}</small></div>{account && !localMode && <button className="icon-button" onClick={logout} aria-label="Sign out"><LogOut size={17} /></button>}</div>
    </aside>

    <main className="main-content">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <strong>My gallery</strong></div><div className="mode-badge"><span className={localMode ? 'local-dot' : 'cloud-dot'} />{localMode ? 'Local development' : 'AWS + Google Cloud'}</div></header>
      <div className="page-content">
        <section className="page-heading"><div><div className="eyebrow">A PLACE FOR YOUR PERSPECTIVE</div><h1>Life, in your light.</h1><p>A private home for the moments you want to keep.</p></div>{account && <button className="button primary upload-main" onClick={() => setUploadOpen(true)}><Plus size={19} /> Upload photo</button>}</section>
        {localMode && <div className="dev-banner"><Cloud size={16} /><span>Local preview · Photos stay on this computer. Microsoft sign-in and cloud services are enabled after deployment.</span></div>}
        {error && <div className="error-banner" role="alert"><span>{error}</span>{account && <button className="button subtle" onClick={() => refresh(true)}>Retry</button>}</div>}

        {!account ? <section className="sign-in-panel"><div className="hero-aperture"><Aperture size={62} strokeWidth={1} /></div><span className="eyebrow">A GALLERY OF YOUR OWN</span><h2>Make room for your moments.</h2><p>Sign in to upload, collect and revisit your photographs.<br />Your gallery is private, from the very first frame.</p><button className="button primary" disabled={authLoading || !!configurationError} onClick={login}>{authLoading ? <LoaderCircle size={18} className="spin" /> : <LogIn size={18} />} Sign in with Microsoft</button><small><ShieldCheck size={14} /> Protected with Microsoft Entra ID</small></section>
          : <>
            <section className="stats" aria-label="Gallery statistics"><div className="stat"><span className="stat-icon"><Images size={20} /></span><div><span>Photographs</span><strong>{photos.length.toString().padStart(2, '0')}</strong></div></div><div className="stat"><span className="stat-icon"><Check size={20} /></span><div><span>Ready to view</span><strong>{ready.toString().padStart(2, '0')}</strong></div></div><div className="stat"><span className="stat-icon"><Cloud size={20} /></span><div><span>Original file size</span><strong>{totalBytes ? formatSize(totalBytes) : '0 MB'}</strong></div></div><div className="stat privacy-stat"><ShieldCheck size={27} strokeWidth={1.5} /><div><strong>Just for you</strong><span>Every photo is private</span></div></div></section>
            <section className="gallery-section"><div className="gallery-toolbar"><div className="tabs" aria-label="Filter photos">{[['all', 'All photos'], ['ready', 'Ready'], ['processing', 'Processing']].map(([value, label]) => <button key={value} className={filter === value ? 'selected' : ''} aria-pressed={filter === value} onClick={() => setFilter(value)}>{label}{value === 'processing' && processing.length > 0 && <span className="tab-count">{processing.length}</span>}</button>)}</div><div className="gallery-controls"><label className="search-box"><Search size={17} /><input aria-label="Search photo titles" placeholder="Find a moment…" value={search} onChange={(event) => setSearch(event.target.value)} /></label><select className="sort-select" aria-label="Sort photos" value={sort} onChange={(event) => setSort(event.target.value)}><option value="newest">Newest first</option><option value="oldest">Oldest first</option><option value="title">Title A–Z</option></select></div></div>
              {loading ? <div className="loading-state"><LoaderCircle className="spin" size={30} /><p>Opening your gallery…</p></div>
                : photos.length === 0 ? <div className="empty-state"><div className="empty-art" aria-hidden="true"><div className="empty-frame frame-back" /><div className="empty-frame frame-front"><div className="frame-sun" /><div className="frame-mountain mountain-one" /><div className="frame-mountain mountain-two" /></div><span className="art-spark">✦</span></div><span className="eyebrow">EVERY COLLECTION STARTS WITH ONE</span><h2>Your first frame is waiting.</h2><p>A favorite place. A familiar face. A fleeting detail.<br />Bring a photo, and make this space your own.</p><button className="button primary" onClick={() => setUploadOpen(true)}><ImagePlus size={18} /> Upload your first photo</button><span className="empty-caption">JPEG, PNG or WebP · Up to 5 MB per photo</span></div>
                  : visible.length === 0 ? <div className="no-results"><Search size={28} /><h2>No moments found.</h2><p>Try another title or choose a different filter.</p><button className="button secondary" onClick={() => { setSearch(''); setFilter('all'); }}>Show all photos</button></div>
                    : <div className="photo-grid">{visible.map((photo) => <article className="photo-card" key={photo.id}><button className="photo-image" onClick={() => setSelected(photo)} aria-label={`Open ${photo.title}`}>
                      {photo.status === 'ready' ? <img src={mediaUrl(photo.thumbnail_url)} alt={photo.title} loading="lazy" /> : <div className={`photo-placeholder ${photo.status === 'failed' ? 'failed' : ''}`}>{photo.status === 'failed' ? <><Images size={30} /><span>Couldn’t process this photo</span></> : <><LoaderCircle className="spin" size={27} /><span>Preparing your preview</span></>}</div>}
                      <span className="card-overlay"><Pencil size={15} /> View photo</span></button><div className="photo-meta"><div><h3>{photo.title}</h3><p>{formatDate(photo.created_at)} <span>·</span> {formatSize(photo.size)}</p></div>{photo.status === 'ready' ? <ShieldCheck size={17} className="private-icon" aria-label="Private photo" /> : <span className={`status-label ${photo.status}`}>{photo.status === 'failed' ? 'Failed' : 'Processing'}</span>}</div></article>)}</div>}
            </section>
          </>}
        <footer className="page-footer"><span>Made for your point of view.</span><span><ShieldCheck size={13} /> Private by design{analyticsAvailable && <button onClick={() => { localStorage.removeItem('luma-analytics'); window.location.reload(); }}>Reset analytics consent</button>}</span></footer>
      </div>
    </main>
    {uploadOpen && <UploadDialog onClose={() => setUploadOpen(false)} onUploaded={() => changed('Photo uploaded. Your preview will appear shortly.')} />}
    {selected && <PhotoDialog photo={selected} onClose={() => setSelected(null)} onChanged={changed} />}
    {aboutOpen && <Modal title="One gallery. Two clouds." onClose={() => setAboutOpen(false)}><div className="about-content"><p>Luma is a small, complete gallery built to explore cloud architecture.</p><div className="cloud-description"><Cloud size={23} /><div><h3>Amazon Web Services</h3><p>CloudFront serves this interface from a private S3 bucket. Microsoft Entra ID handles the required sign-in.</p></div></div><div className="cloud-description"><Images size={23} /><div><h3>Google Cloud</h3><p>Cloud Run serves the API, Firestore stores photo records, and private Cloud Storage holds the images. Each upload triggers a function through Eventarc to create a thumbnail.</p></div></div><p className="about-footnote">{localMode ? 'You’re currently using local substitutes: SQLite, local files and a background processing task.' : 'The API checks your Microsoft access token before allowing access to your photo records.'}</p></div></Modal>}
    {notice && <div className="toast" role="status"><Check size={18} />{notice}</div>}
    {analyticsAvailable && !analyticsConsent && <div className="consent-banner" role="region" aria-label="Analytics preferences"><p>Allow optional Google Analytics to measure gallery use? Photo titles, images and account details are never sent.</p><div><button className="button secondary" onClick={() => consent('no')}>No thanks</button><button className="button primary" onClick={() => consent('yes')}>Allow analytics</button></div></div>}
  </div>;
}
