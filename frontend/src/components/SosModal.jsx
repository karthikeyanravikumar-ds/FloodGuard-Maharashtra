import React, { useEffect, useState } from 'react';
import { AlertTriangle, Building2, Mail, Phone, X, CheckCircle2 } from 'lucide-react';
import { api } from '../api';

const QUICK_NOTES = [
  'Floodwater rising near village',
  'Medical / ambulance support required',
  'Road blocked — evacuation needed',
  'Residents stranded — rescue required',
];

export default function SosModal({ open, onClose, village, district, t = (k) => k }) {
  const [contacts, setContacts] = useState(null);
  const [sendAdmin, setSendAdmin] = useState(true);
  const [sendPost, setSendPost] = useState(true);
  const [note, setNote] = useState('');
  const [phone, setPhone] = useState('');
  const [sending, setSending] = useState(false);
  const [receipt, setReceipt] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [open, onClose]);

  useEffect(() => {
    if (!open || !village) return;
    setReceipt(null);
    setError('');
    api.getSosContacts(village, district)
      .then(setContacts)
      .catch((e) => setError(e.message));
  }, [open, village, district]);

  if (!open) return null;

  const handleDispatch = async () => {
    const targets = [];
    if (sendAdmin) targets.push('admin_office');
    if (sendPost) targets.push('post_office');
    if (!targets.length) {
      setError('Select at least one office to notify.');
      return;
    }
    setSending(true);
    setError('');
    try {
      const res = await api.dispatchSos({
        village,
        district,
        note,
        sender_phone: phone,
        targets,
      });
      setReceipt(res.receipt);
    } catch (e) {
      setError(e.message);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
          <div>
            <div style={{ fontSize: '17px', fontWeight: 700, color: '#b91c1c', display: 'flex', alignItems: 'center', gap: '7px' }}>
              <AlertTriangle size={18} /> {t('sos_title') === 'sos_title' ? 'Emergency SOS Dispatch' : t('sos_title')}
            </div>
            <div style={{ fontSize: '12.5px', color: '#64748b', marginTop: '2px' }}>
              {t('sos_subtitle') === 'sos_subtitle' ? 'Direct alert to Local Administration Office & Village Post Office' : t('sos_subtitle')}
            </div>
          </div>
          <button className="btn btn-sm" onClick={onClose} aria-label="Close">
            <X size={14} />
          </button>
        </div>

        <div className="alert-box alert-danger" style={{ marginBottom: '14px' }}>
          <strong>Active Location:</strong> {village} | Taluka: {contacts?.taluka || '--'} | District: {contacts?.district || district}
        </div>

        {error && <div className="alert-box alert-warn">{error}</div>}

        {receipt ? (
          <div>
            <div className="alert-box alert-success">
              <div style={{ fontWeight: 700, fontSize: '14.5px', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <CheckCircle2 size={16} /> SOS Alert Dispatched ({receipt.sos_id})
              </div>
              <div style={{ fontSize: '12.5px' }}>
                Logged at {new Date(receipt.timestamp_utc).toLocaleTimeString()} for <strong>{receipt.village}</strong> ({receipt.district}).
              </div>
              <ul style={{ margin: '8px 0 0 0', paddingLeft: '18px', fontSize: '12.5px' }}>
                {receipt.dispatched_to.map((t, i) => (
                  <li key={i}><strong>{t}</strong></li>
                ))}
              </ul>
            </div>

            <div style={{ fontSize: '12px', fontWeight: 700, marginBottom: '8px', textTransform: 'uppercase', letterSpacing: '0.04em', color: '#64748b' }}>
              Direct Voice Helplines
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '14px' }}>
              <a className="btn btn-primary" href={`tel:${contacts?.admin_office?.helpline || '1077'}`} style={{ textDecoration: 'none' }}>
                <Phone size={13} /> DDMA ({contacts?.admin_office?.helpline || '1077'})
              </a>
              <a className="btn" href={`tel:${contacts?.post_office?.helpline || '18002666868'}`} style={{ textDecoration: 'none' }}>
                <Phone size={13} /> Post Helpline
              </a>
              <a className="btn" href="tel:112" style={{ textDecoration: 'none' }}>
                <Phone size={13} /> Emergency 112
              </a>
              <a className="btn" href="tel:108" style={{ textDecoration: 'none' }}>
                <Phone size={13} /> Ambulance 108
              </a>
            </div>
            <button className="btn" style={{ width: '100%' }} onClick={onClose}>Close</button>
          </div>
        ) : (
          <div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginBottom: '14px' }}>
              <label className="sos-target-card">
                <input type="checkbox" checked={sendAdmin} onChange={(e) => setSendAdmin(e.target.checked)} />
                <div>
                  <div style={{ fontWeight: 700, fontSize: '13.5px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Building2 size={14} /> {contacts?.admin_office?.name || 'Local Administration Office'}
                  </div>
                  <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>
                    {contacts?.admin_office?.secondary} | Helpline: {contacts?.admin_office?.helpline || '1077'} / {contacts?.admin_office?.phone}
                  </div>
                </div>
              </label>

              <label className="sos-target-card">
                <input type="checkbox" checked={sendPost} onChange={(e) => setSendPost(e.target.checked)} />
                <div>
                  <div style={{ fontWeight: 700, fontSize: '13.5px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Mail size={14} /> {contacts?.post_office?.name || 'Village Post Office'}
                  </div>
                  <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>
                    {contacts?.post_office?.secondary} | Helpline: {contacts?.post_office?.helpline || '1800-266-6868'}
                  </div>
                </div>
              </label>
            </div>

            <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '6px', color: '#334155' }}>Quick Situation Tag:</div>
            <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginBottom: '10px' }}>
              {QUICK_NOTES.map((qn) => (
                <button
                  key={qn}
                  type="button"
                  className={`btn btn-sm ${note === qn ? 'btn-primary' : ''}`}
                  onClick={() => setNote(qn)}
                >
                  {qn}
                </button>
              ))}
            </div>

            <textarea
              rows={2}
              placeholder="Describe emergency situation (optional)..."
              value={note}
              onChange={(e) => setNote(e.target.value)}
              style={{ width: '100%', padding: '9px 10px', borderRadius: '8px', border: '1px solid #cbd5e1', fontFamily: 'inherit', marginBottom: '10px', fontSize: '13px' }}
            />

            <input
              type="tel"
              placeholder="Callback mobile number (optional)"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              style={{ width: '100%', padding: '9px 10px', borderRadius: '8px', border: '1px solid #cbd5e1', fontFamily: 'inherit', marginBottom: '14px', fontSize: '13px' }}
            />

            <button
              className="btn btn-sos"
              style={{ width: '100%', padding: '11px' }}
              onClick={handleDispatch}
              disabled={sending}
            >
              <AlertTriangle size={15} />
              {sending ? 'Dispatching SOS Alert...' : 'Send SOS Alert to Administration & Post Office'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
