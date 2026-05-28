import React, { useEffect, useRef, useState } from "react";

const API_URL = process.env.REACT_APP_API_URL || "http://localhost:8000";

export default function AnalysisPage() {
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [patientName, setPatientName] = useState("");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const acceptFile = (f) => {
    if (!f) return;
    const ok = ["image/jpeg", "image/jpg", "image/png"].includes(f.type);
    if (!ok) {
      setError("Format tidak didukung. Gunakan JPG, JPEG, atau PNG.");
      return;
    }
    setError(null);
    setResult(null);
    setFile(f);
  };

  const onPick = (e) => acceptFile(e.target.files?.[0]);
  const onDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    acceptFile(e.dataTransfer.files?.[0]);
  };

  const reset = () => {
    setFile(null);
    setResult(null);
    setError(null);
    setPatientName("");
    setNotes("");
    if (inputRef.current) inputRef.current.value = "";
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setResult(null);
    setError(null);

    const fd = new FormData();
    fd.append("file", file);
    if (patientName) fd.append("patient_name", patientName);
    if (notes) fd.append("notes", notes);

    try {
      const res = await fetch(`${API_URL}/predict`, { method: "POST", body: fd });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.detail || `Error ${res.status}`);
      } else {
        setResult(data);
      }
    } catch (err) {
      setError("Gagal terhubung ke server. Pastikan backend berjalan.");
    } finally {
      setLoading(false);
    }
  };

  const isTB = result?.label === "Tuberculosis";
  const confPct = result ? (result.confidence * 100).toFixed(1) : null;

  return (
    <main className="max-w-5xl mx-auto px-6 py-10">
      <div className="mb-8">
        <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
          Analisis X-ray Dada
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Unggah citra X-ray untuk mendapatkan prediksi awal Tuberkulosis.
        </p>
      </div>

      <form onSubmit={onSubmit} className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Left: form */}
        <section className="lg:col-span-3 bg-white border border-slate-200 rounded-xl shadow-sm p-6">
          <label
            htmlFor="fileInput"
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
            className={`block cursor-pointer rounded-lg border-2 border-dashed transition-colors p-6 text-center ${
              dragOver
                ? "border-brand-500 bg-brand-50"
                : file
                ? "border-brand-500 bg-brand-50/40"
                : "border-slate-300 hover:border-brand-500 hover:bg-slate-50"
            }`}
          >
            {previewUrl ? (
              <div className="flex flex-col items-center gap-3">
                <img
                  src={previewUrl}
                  alt="Preview X-ray"
                  className="max-h-56 rounded-md border border-slate-200 object-contain bg-white"
                />
                <div className="text-xs text-slate-600 break-all">{file.name}</div>
                <button
                  type="button"
                  onClick={(e) => {
                    e.preventDefault();
                    reset();
                  }}
                  className="text-xs font-medium text-slate-600 hover:text-brand-600 underline-offset-2 hover:underline"
                >
                  Ganti gambar
                </button>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-2 py-6">
                <div className="w-10 h-10 rounded-full bg-brand-50 text-brand-600 flex items-center justify-center">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    className="w-5 h-5"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="M12 16V4" />
                    <path d="M5 11l7-7 7 7" />
                    <path d="M5 20h14" />
                  </svg>
                </div>
                <div className="text-sm text-slate-700">
                  <span className="font-medium text-brand-600">Pilih file</span>{" "}
                  atau drag & drop
                </div>
                <div className="text-xs text-slate-500">
                  JPG, JPEG, PNG &middot; maks. ~10MB
                </div>
              </div>
            )}
            <input
              ref={inputRef}
              id="fileInput"
              type="file"
              accept="image/png,image/jpeg,image/jpg"
              onChange={onPick}
              className="hidden"
            />
          </label>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-6">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1.5">
                Nama Pasien <span className="text-slate-400">(opsional)</span>
              </label>
              <input
                type="text"
                value={patientName}
                onChange={(e) => setPatientName(e.target.value)}
                placeholder="Mis. Budi Santoso"
                className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-md placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1.5">
                Catatan Klinis <span className="text-slate-400">(opsional)</span>
              </label>
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Mis. batuk 3 minggu, demam ringan"
                className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-md placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
              />
            </div>
          </div>

          {error && (
            <div className="mt-5 text-sm text-red-700 bg-red-50 border border-red-200 rounded-md px-3 py-2">
              {error}
            </div>
          )}

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <button
              type="submit"
              disabled={!file || loading}
              className="inline-flex items-center justify-center gap-2 bg-brand-600 hover:bg-brand-700 disabled:bg-slate-300 disabled:cursor-not-allowed text-white text-sm font-medium px-5 py-2.5 rounded-md shadow-sm transition-colors"
            >
              {loading ? (
                <>
                  <svg
                    className="animate-spin h-4 w-4"
                    xmlns="http://www.w3.org/2000/svg"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    />
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"
                    />
                  </svg>
                  Memproses...
                </>
              ) : (
                "Analisis Sekarang"
              )}
            </button>
            {file && !loading && (
              <button
                type="button"
                onClick={reset}
                className="text-sm font-medium text-slate-600 hover:text-slate-900 px-3 py-2"
              >
                Reset
              </button>
            )}
          </div>
        </section>

        {/* Right: result */}
        <section className="lg:col-span-2 space-y-4">
          <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-6 min-h-[280px]">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900">Hasil Analisis</h3>
              {result && (
                <span
                  className={`text-[11px] font-semibold uppercase tracking-wide px-2 py-0.5 rounded-full ${
                    isTB
                      ? "bg-red-50 text-red-700 border border-red-200"
                      : "bg-emerald-50 text-emerald-700 border border-emerald-200"
                  }`}
                >
                  {isTB ? "Positif" : "Negatif"}
                </span>
              )}
            </div>

            {!result && !loading && (
              <div className="mt-8 text-center text-sm text-slate-500">
                Belum ada hasil. Unggah X-ray untuk memulai.
              </div>
            )}

            {loading && (
              <div className="mt-8 text-center text-sm text-slate-500">
                Menganalisis citra...
              </div>
            )}

            {result && (
              <div className="mt-4 animate-fade-in">
                <div
                  className={`flex items-center gap-3 p-4 rounded-lg border ${
                    isTB
                      ? "bg-red-50 border-red-200"
                      : "bg-emerald-50 border-emerald-200"
                  }`}
                >
                  <div
                    className={`w-10 h-10 rounded-full flex items-center justify-center ${
                      isTB ? "bg-red-600" : "bg-emerald-600"
                    } text-white`}
                  >
                    {isTB ? (
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        className="w-5 h-5"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d="M12 9v4" />
                        <path d="M12 17h.01" />
                        <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
                      </svg>
                    ) : (
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        className="w-5 h-5"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d="M20 6L9 17l-5-5" />
                      </svg>
                    )}
                  </div>
                  <div className="min-w-0">
                    <div
                      className={`text-base font-semibold ${
                        isTB ? "text-red-900" : "text-emerald-900"
                      }`}
                    >
                      {isTB ? "Tuberkulosis Terdeteksi" : "Tidak Terdeteksi TB"}
                    </div>
                    <div className="text-xs text-slate-600 mt-0.5">
                      Confidence{" "}
                      <span className="font-mono font-semibold text-slate-900">
                        {confPct}%
                      </span>
                    </div>
                  </div>
                </div>

                {/* Confidence bar */}
                <div className="mt-4">
                  <div className="flex justify-between text-xs text-slate-500 mb-1">
                    <span>Keyakinan model</span>
                    <span>{confPct}%</span>
                  </div>
                  <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${
                        isTB ? "bg-red-500" : "bg-emerald-500"
                      }`}
                      style={{ width: `${confPct}%` }}
                    />
                  </div>
                </div>

                {(patientName || notes) && (
                  <dl className="mt-5 space-y-2 text-sm">
                    {patientName && (
                      <div className="flex gap-3">
                        <dt className="w-24 shrink-0 text-slate-500">Pasien</dt>
                        <dd className="text-slate-900 font-medium">
                          {patientName}
                        </dd>
                      </div>
                    )}
                    {notes && (
                      <div className="flex gap-3">
                        <dt className="w-24 shrink-0 text-slate-500">Catatan</dt>
                        <dd className="text-slate-900">{notes}</dd>
                      </div>
                    )}
                  </dl>
                )}

                <div className="mt-5 pt-4 border-t border-slate-100">
                  <div className="text-xs font-semibold text-slate-700 mb-2">
                    Rekomendasi
                  </div>
                  <ul className="space-y-1.5 text-sm text-slate-700">
                    {isTB ? (
                      <>
                        <li className="flex gap-2">
                          <span className="text-red-500 mt-0.5">&bull;</span>
                          Konsultasi dengan dokter spesialis paru.
                        </li>
                        <li className="flex gap-2">
                          <span className="text-slate-400 mt-0.5">&bull;</span>
                          Lakukan tes sputum dan pemeriksaan darah lanjutan.
                        </li>
                        <li className="flex gap-2">
                          <span className="text-slate-400 mt-0.5">&bull;</span>
                          Gunakan masker medis dan batasi kontak erat.
                        </li>
                      </>
                    ) : (
                      <>
                        <li className="flex gap-2">
                          <span className="text-emerald-500 mt-0.5">&bull;</span>
                          Tidak ditemukan indikasi TB pada citra ini.
                        </li>
                        <li className="flex gap-2">
                          <span className="text-slate-400 mt-0.5">&bull;</span>
                          Tetap jaga kesehatan paru dan periksa rutin.
                        </li>
                      </>
                    )}
                  </ul>
                </div>
              </div>
            )}
          </div>

          <div className="text-xs text-slate-500 leading-relaxed px-1">
            Hasil bersifat indikatif dan tidak menggantikan evaluasi
            radiolog/dokter. Diagnosis pasti memerlukan tes mikrobiologi.
          </div>
        </section>
      </form>
    </main>
  );
}
