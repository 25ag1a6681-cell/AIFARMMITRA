import { useEffect, useMemo, useRef, useState } from "react";
import { getHealth, getTreatments, uploadLeafImage, validateImageFile } from "./api.js";
import { copy, getCategoryLabel, getVoiceNavigation } from "./copy.js";

const icons = {
  leaf: <path d="M20 4C11 4 5 7.6 5 14a6 6 0 0 0 6 6c6.4 0 10-6 9-16ZM4 21c3-5 7-8 12-11" />,
  camera: <><path d="M4 7h3l2-3h6l2 3h3a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2Z" /><circle cx="12" cy="13" r="3" /></>,
  arrow: <><path d="M5 12h14" /><path d="m13 6 6 6-6 6" /></>,
  shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
  mic: <><rect x="9" y="2" width="6" height="12" rx="3" /><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3m-4 0h8" /></>,
  speaker: <><path d="M11 5 6 9H3v6h3l5 4V5ZM15.5 8.5a5 5 0 0 1 0 7m3-10a9 9 0 0 1 0 13" /></>,
  home: <><path d="m3 10 9-7 9 7" /><path d="M5 9v12h14V9M9 21v-7h6v7" /></>,
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5m0-8h.01" /></>,
  help: <><circle cx="12" cy="12" r="9" /><path d="M9.5 9a2.5 2.5 0 1 1 4.2 1.8c-1.1 1-1.7 1.3-1.7 2.7m0 3h.01" /></>,
};

function Icon({ name, size = 20 }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{icons[name]}</svg>;
}

function App() {
  const [language, setLanguage] = useState("te");
  const [page, setPage] = useState("home");
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [voiceMessage, setVoiceMessage] = useState("");
  const [listening, setListening] = useState(false);
  const [treatmentDisease, setTreatmentDisease] = useState("Rice Blast");
  const [treatmentData, setTreatmentData] = useState(null);
  const [treatmentBusy, setTreatmentBusy] = useState(false);
  const [modelHealth, setModelHealth] = useState(null);
  const [modelHealthError, setModelHealthError] = useState(false);
  const [modelHealthLoading, setModelHealthLoading] = useState(true);
  const fileInput = useRef(null);
  const cameraInput = useRef(null);
  const t = copy[language];
  const previewUrl = useMemo(() => (file ? URL.createObjectURL(file) : ""), [file]);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  useEffect(() => {
    let active = true;
    getHealth()
      .then((health) => { if (active) setModelHealth(health); })
      .catch(() => { if (active) setModelHealthError(true); })
      .finally(() => { if (active) setModelHealthLoading(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);

  useEffect(() => {
    if (page !== "treatments") return undefined;
    let active = true;
    setTreatmentBusy(true);
    setTreatmentData(null);
    getTreatments(treatmentDisease)
      .then((data) => { if (active) setTreatmentData(data); })
      .catch(() => {
        if (active) setTreatmentData({ verified: false, treatments: [], message: t.serviceError });
      })
      .finally(() => { if (active) setTreatmentBusy(false); });
    return () => { active = false; };
  }, [page, treatmentDisease, t.serviceError]);

  function chooseFile(event) {
    const selected = event.target.files?.[0] || null;
    event.target.value = "";
    if (!selected) return;
    const issue = validateImageFile(selected, language);
    if (issue) {
      setError(issue);
      setFile(null);
      return;
    }
    setError("");
    setFile(selected);
  }

  async function submitImage(event) {
    event.preventDefault();
    if (!file) {
      setError(t.noResult);
      return;
    }
    setBusy(true);
    setError("");
    try {
      const prediction = await uploadLeafImage(file, language);
      setResult(prediction);
      setFile(null);
      setPage("results");
    } catch (problem) {
      setError(problem.message || t.uploadError);
    } finally {
      setBusy(false);
    }
  }

  function speakResult() {
    if (!window.speechSynthesis) {
      setVoiceMessage(t.speakUnsupported);
      return;
    }
    const voices = window.speechSynthesis.getVoices();
    const voice = language === "te"
      ? voices.find((candidate) => candidate.lang.toLowerCase().startsWith("te"))
      : voices.find((candidate) => candidate.lang.toLowerCase().startsWith("en"));
    if (!voice) {
      setVoiceMessage(t.speakUnsupported);
      return;
    }
    const label = result?.predicted_class
      ? getCategoryLabel(result.predicted_class, language)
      : t.uncertain;
    const text = result?.status === "prediction"
      ? `${t.candidate}: ${label}. ${t.resultDisclaimer}`
      : t.uncertainBody;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = language === "te" ? "te-IN" : "en-IN";
    utterance.voice = voice;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
    setVoiceMessage("");
  }

  function startVoiceNavigation() {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      setVoiceMessage(t.voiceUnsupported);
      return;
    }
    const recognition = new Recognition();
    recognition.lang = language === "te" ? "te-IN" : "en-IN";
    recognition.interimResults = false;
    recognition.onstart = () => { setListening(true); setVoiceMessage(""); };
    recognition.onerror = () => {
      setListening(false);
      setVoiceMessage(t.voiceUnsupported);
    };
    recognition.onend = () => setListening(false);
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      const destination = getVoiceNavigation(transcript);
      if (destination) {
        setPage(destination);
        setVoiceMessage("");
      } else {
        setVoiceMessage(t.voiceUnsupported);
      }
    };
    try {
      recognition.start();
    } catch {
      setListening(false);
      setVoiceMessage(t.voiceUnsupported);
    }
  }

  const nav = [
    ["home", t.home],
    ["detect", t.detect],
    ["treatments", t.guidance],
    ["about", t.about],
    ["help", t.help],
  ];
  const mobileNav = [
    ["home", <Icon name="home" size={19} />, t.home],
    ["detect", <Icon name="camera" size={19} />, t.detect],
    ["treatments", <Icon name="shield" size={19} />, t.guidance],
    ["about", <Icon name="info" size={19} />, t.about],
    ["help", <Icon name="help" size={19} />, t.help],
  ];

  return (
    <div className="app-shell">
      <header className="topbar">
        <button className="brand" onClick={() => setPage("home")} aria-label={t.homeNav}>
          <span className="brand-mark"><Icon name="leaf" size={22} /></span>
          <span><strong>{t.brand}</strong><small>{t.tagline}</small></span>
        </button>
        <nav className="desktop-nav" aria-label="Main navigation">
          {nav.map(([key, label]) => (
            <button key={key} className={page === key ? "nav-link active" : "nav-link"} onClick={() => setPage(key)}>{label}</button>
          ))}
        </nav>
        <div className="topbar-actions">
          <button className="voice-nav" onClick={startVoiceNavigation} aria-label={t.voiceNav}>
            <Icon name="mic" size={18} /><span>{listening ? t.voiceListening : t.voiceNav}</span>
          </button>
          <button className="language-toggle" onClick={() => setLanguage(language === "te" ? "en" : "te")}>{t.language}</button>
        </div>
      </header>

      <main>
        {page === "home" && (
          <HomePage t={t} onStart={() => setPage("detect")} onTreatments={() => setPage("treatments")} />
        )}
        {page === "detect" && (
          <section className="page-wrap detect-page">
            <div className="page-heading"><span className="eyebrow">{t.detect}</span><h1>{t.uploadTitle}</h1><p>{t.uploadText}</p></div>
            <ModelCoverageNote health={modelHealth} failed={modelHealthError} loading={modelHealthLoading} language={language} t={t} />
            <form className="upload-card" onSubmit={submitImage}>
              <div className={file ? "drop-zone has-image" : "drop-zone"}>
                {file && previewUrl ? <img className="preview-image" src={previewUrl} alt="Selected paddy leaf preview" /> : <div className="upload-illustration"><Icon name="camera" size={32} /></div>}
                <div className="drop-copy">
                  <strong>{file ? file.name : t.uploadTitle}</strong>
                  <span>{file ? `${(file.size / (1024 * 1024)).toFixed(2)} MB` : t.uploadText}</span>
                  <div className="upload-buttons">
                    <button className="button button-secondary" type="button" onClick={() => fileInput.current?.click()}>{t.choose}</button>
                    <button className="button button-secondary" type="button" onClick={() => cameraInput.current?.click()}><Icon name="camera" size={17} />{t.camera}</button>
                  </div>
                  <input ref={fileInput} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" onChange={chooseFile} />
                  <input ref={cameraInput} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={chooseFile} />
                  {file && <button className="text-button" type="button" onClick={() => setFile(null)}>{t.remove}</button>}
                </div>
              </div>
              {error && <p className="inline-error" role="alert">{error}</p>}
              <button className="button button-primary submit-button" type="submit" disabled={busy || !file}>
                {busy ? <><span className="spinner" />{t.analyzing}</> : <>{t.analyze}<Icon name="arrow" size={18} /></>}
              </button>
            </form>
            <SafetyNote t={t} />
          </section>
        )}
        {page === "results" && (
          <section className="page-wrap result-page">
            <button className="back-link" onClick={() => setPage("detect")}>← {t.detect}</button>
            <div className="page-heading"><span className="eyebrow">{t.resultTitle}</span><h1>{t.resultTitle}</h1></div>
            <ModelCoverageNote health={modelHealth} failed={modelHealthError} loading={modelHealthLoading} language={language} t={t} />
            {!result ? <div className="notice-card">{t.noResult}</div> : (
              <div className={result.status === "uncertain" ? "result-card uncertain-card" : "result-card"}>
                <div className="result-symbol"><Icon name={result.status === "uncertain" ? "shield" : "leaf"} size={30} /></div>
                <span className="result-kicker">{result.status === "uncertain" ? t.uncertain : t.candidate}</span>
                <h2>{result.status === "prediction" ? getCategoryLabel(result.predicted_class, language) : t.uncertain}</h2>
                <p>{result.status === "uncertain" ? t.uncertainBody : t.resultDisclaimer}</p>
                {result.status === "prediction" && <span className="result-caveat">{t.resultDisclaimer}</span>}
                <button className="button button-secondary" onClick={speakResult}><Icon name="speaker" size={18} />{t.hearResult}</button>
                {voiceMessage && <p className="inline-message" role="status">{voiceMessage}</p>}
                <div className="result-actions">
                  <button className="button button-primary" onClick={() => setPage("treatments")}>{t.guidance}<Icon name="arrow" size={18} /></button>
                  <button className="text-button" onClick={() => setPage("detect")}>{t.start}</button>
                </div>
              </div>
            )}
            <SafetyNote t={t} />
          </section>
        )}
        {page === "treatments" && (
          <section className="page-wrap treatments-page">
            <div className="page-heading"><span className="eyebrow">{t.guidance}</span><h1>{t.treatmentTitle}</h1><p>{t.treatmentText}</p></div>
            <label className="select-label" htmlFor="disease-select">{t.selectDisease}</label>
            <select id="disease-select" value={treatmentDisease} onChange={(event) => setTreatmentDisease(event.target.value)}>
              {t.classNames.map((name) => <option key={name} value={name}>{getCategoryLabel(name, language)}</option>)}
            </select>
            <div className="treatment-card" aria-live="polite">
              {treatmentBusy ? <p>{t.loading}</p> : treatmentData?.verified ? (
                <div>{treatmentData.treatments.map((entry, index) => <TreatmentEntry key={`${entry.product_name}-${index}`} entry={entry} t={t} />)}</div>
              ) : (
                <><span className="treatment-icon"><Icon name="shield" size={24} /></span><h2>{treatmentData?.error || t.unavailable}</h2></>
              )}
            </div>
            <SafetyNote t={t} />
          </section>
        )}
        {page === "about" && <InfoPage title={t.aboutTitle} text={t.aboutText} t={t} />}
        {page === "help" && <HelpPage t={t} />}
      </main>

      <footer className="footer"><div className="footer-brand"><span className="brand-mark small"><Icon name="leaf" size={17} /></span><strong>{t.brand}</strong></div><p>{t.footer}</p><span>© {new Date().getFullYear()} AI FARM MITRA</span></footer>
      {voiceMessage && <div className="toast" role="status">{voiceMessage}</div>}
      <nav className="mobile-nav" aria-label="Mobile navigation">
        {mobileNav.map(([key, icon, label]) => (
          <button key={key} className={page === key ? "mobile-nav-item active" : "mobile-nav-item"} onClick={() => setPage(key)}>{icon}<span>{label}</span></button>
        ))}
      </nav>
    </div>
  );
}

function HomePage({ t, onStart, onTreatments }) {
  return (
    <>
      <section className="hero">
        <div className="hero-content">
          <span className="eyebrow"><span className="eyebrow-dot" />{t.heroEyebrow}</span>
          <h1>{t.heroTitle.split("\n").map((line) => <span key={line}>{line}</span>)}</h1>
          <p>{t.heroText}</p>
          <button className="button button-primary hero-button" onClick={onStart}>{t.start}<Icon name="arrow" size={19} /></button>
          <div className="hero-trust"><Icon name="shield" size={17} /><span>{t.safeTitle}</span></div>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="sun-disc" /><div className="field field-back" /><div className="field field-front" />
          <div className="leaf-stem stem-one"><i /><i /><i /><i /></div>
          <div className="leaf-stem stem-two"><i /><i /><i /></div>
          <div className="photo-tag"><span className="photo-tag-icon"><Icon name="camera" size={18} /></span><span><b>పంట పరిశీలన</b><small>పంట ఆరోగ్యం · రైతు మిత్ర</small></span></div>
        </div>
      </section>
      <section className="how-section section-wrap">
        <div className="section-title"><span className="eyebrow">01 / {t.detect}</span><h2>{t.howTitle}</h2></div>
        <div className="steps-grid">
          {[t.howOne, t.howTwo, t.howThree].map((step, index) => <article className="step-card" key={step}><span className="step-number">0{index + 1}</span><span className="step-icon"><Icon name={index === 0 ? "camera" : index === 1 ? "leaf" : "shield"} /></span><p>{step}</p></article>)}
        </div>
      </section>
      <section className="safety-banner section-wrap">
        <span className="safety-icon"><Icon name="shield" size={26} /></span><div><h2>{t.safeTitle}</h2><p>{t.safeText}</p></div><button className="text-arrow" onClick={onTreatments}><Icon name="arrow" /></button>
      </section>
    </>
  );
}

function SafetyNote({ t }) {
  return <aside className="safety-note"><Icon name="shield" size={18} /><p><strong>{t.safeTitle}.</strong> {t.safeText}</p></aside>;
}

function ModelCoverageNote({ health, failed, loading, language, t }) {
  if (loading) {
    return <aside className="safety-note" role="status"><Icon name="shield" size={18} /><p>{t.coverageLoading}</p></aside>;
  }
  const supported = health?.supported_classes || [];
  const unsupported = health?.unsupported_classes || [];
  return (
    <aside className="safety-note" role="status">
      <Icon name="shield" size={18} />
      <p>
        <strong>{t.coverageTitle}.</strong>{" "}
        {failed
          ? t.coverageError
          : health?.prediction_ready
            ? t.coverageWarning
            : health?.model_ready
              ? t.coveragePartialModel
              : t.coverageNoModel}
        {health?.model_ready && (
          <>
            <br /><strong>{t.coverageSupported}:</strong> {supported.map((name) => getCategoryLabel(name, language)).join(", ")}.
            <br /><strong>{t.coverageUnsupported}:</strong> {unsupported.map((name) => getCategoryLabel(name, language)).join(", ")}.
          </>
        )}
      </p>
    </aside>
  );
}

function InfoPage({ title, text, t }) {
  return <section className="page-wrap info-page"><span className="eyebrow">{t.about}</span><h1>{title}</h1><p className="lead">{text}</p><SafetyNote t={t} /></section>;
}

function HelpPage({ t }) {
  return <section className="page-wrap info-page"><span className="eyebrow">{t.help}</span><h1>{t.helpTitle}</h1><ul className="help-list">{[t.helpOne, t.helpTwo, t.helpThree, t.helpFour].map((item) => <li key={item}><span><Icon name="leaf" size={18} /></span>{item}</li>)}</ul><SafetyNote t={t} /></section>;
}

function TreatmentEntry({ entry, t }) {
  const labels = [
    [t.activeIngredient, entry.active_ingredient],
    [t.formulation, entry.formulation_concentration],
    [t.dosage, entry.verified_dosage],
    [t.method, entry.application_method],
    [t.timing, entry.application_timing],
    [t.precautions, entry.safety_precautions],
    [t.harvest, entry.pre_harvest_interval],
    [t.officialSource, entry.official_source],
  ];
  return <article className="treatment-entry"><span className="verified-badge"><Icon name="shield" size={15} /> {t.verified}</span><h3>{entry.product_name || entry.active_ingredient}</h3><dl>{labels.filter(([, value]) => value).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl></article>;
}

export default App;
