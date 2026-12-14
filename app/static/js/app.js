/* AcneScan - frontend logic */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const HISTORY_KEY = "acnescan.history.v1";
  const HISTORY_MAX = 24;
  const TYPES = window.ACNE_TYPES || {};

  const dropzone = $("dropzone");
  const fileInput = $("fileInput");
  const dzEmpty = $("dzEmpty");
  const dzPreview = $("dzPreview");
  const dzOverlay = $("dzOverlay");
  const dzFileName = $("dzFileName");
  const btnAnalyze = $("btnAnalyze");
  const btnReset = $("btnReset");
  const statusBox = $("status");
  const hasilSection = $("hasil");

  let selectedFile = null;
  let previewDataUrl = null;

  /* ---------------- model info ---------------- */
  async function loadModelInfo() {
    const chip = $("modelChip");
    const chipText = $("modelChipText");
    try {
      const res = await fetch("/api/model");
      if (!res.ok) throw new Error("model belum siap");
      const data = await res.json();
      const m = data.metrics || {};
      chip.classList.add("ok");
      chipText.textContent = "Model siap";
      if (typeof m.test_accuracy === "number") {
        $("statAccuracy").textContent = (m.test_accuracy * 100).toFixed(1) + "%";
        $("mAcc").textContent = (m.test_accuracy * 100).toFixed(1) + "%";
      }
      if (typeof m.test_macro_f1 === "number") $("mF1").textContent = m.test_macro_f1.toFixed(3);
      if (typeof m.test_loss === "number") $("mLoss").textContent = m.test_loss.toFixed(3);
      if (typeof m.epochs_run === "number") $("mEpoch").textContent = m.epochs_run;
      if (typeof m.test_accuracy === "number") {
        $("statImages").textContent = "4.607";
      }
      renderConfusionMatrix(m.confusion_matrix, data.labels || []);
    } catch (err) {
      chip.classList.add("bad");
      chipText.textContent = "Model belum dilatih";
      showStatus("info", "Model belum siap. Jalankan: python training/train.py --epochs 20");
      btnAnalyze.disabled = true;
    }
  }

  function renderConfusionMatrix(cm, labels) {
    if (!Array.isArray(cm) || !cm.length) return;
    const wrap = $("cmWrap");
    const grid = $("cmGrid");
    const n = labels.length;
    grid.style.gridTemplateColumns = `28px repeat(${n}, 1fr)`;
    grid.innerHTML = "";
    grid.appendChild(cell("", "cm-header"));
    labels.forEach((l) => grid.appendChild(cell(l.slice(0, 4), "cm-header")));
    cm.forEach((row, i) => {
      grid.appendChild(cell(labels[i] ? labels[i].slice(0, 4) : "", "cm-header"));
      row.forEach((v, j) => {
        const c = cell(String(v), "cm-cell" + (i === j ? " diagonal" : ""));
        c.style.opacity = String(0.45 + 0.55 * Math.min(1, v / Math.max(1, Math.max.apply(null, row))));
        grid.appendChild(c);
      });
    });
    wrap.hidden = false;
  }

  function cell(text, cls) {
    const d = document.createElement("div");
    d.className = cls;
    d.textContent = text;
    return d;
  }

  /* ---------------- upload ---------------- */
  function openPicker() {
    fileInput.click();
  }

  dropzone.addEventListener("click", openPicker);
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      openPicker();
    }
  });

  ["dragenter", "dragover"].forEach((ev) =>
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.add("dragging");
    })
  );
  ["dragleave", "drop"].forEach((ev) =>
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragging");
    })
  );
  dropzone.addEventListener("drop", (e) => {
    const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (file) setFile(file);
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files && fileInput.files[0]) setFile(fileInput.files[0]);
  });

  function setFile(file) {
    const allowed = ["image/jpeg", "image/png", "image/webp", "image/bmp"];
    const okType = allowed.indexOf(file.type) >= 0 || /\.(jpe?g|png|webp|bmp)$/i.test(file.name);
    if (!okType) return showStatus("error", "Format file tidak didukung. Gunakan JPG, PNG, WEBP, atau BMP.");
    if (file.size > 8 * 1024 * 1024) return showStatus("error", "Ukuran file maksimal 8 MB.");

    selectedFile = file;
    const reader = new FileReader();
    reader.onload = () => {
      previewDataUrl = reader.result;
      dzPreview.src = previewDataUrl;
      dzPreview.hidden = false;
      dzEmpty.hidden = true;
      dzOverlay.hidden = false;
      dzFileName.textContent = file.name;
      btnAnalyze.disabled = false;
      btnReset.hidden = false;
      hideStatus();
    };
    reader.readAsDataURL(file);
  }

  function resetFile() {
    selectedFile = null;
    previewDataUrl = null;
    fileInput.value = "";
    dzPreview.hidden = true;
    dzPreview.removeAttribute("src");
    dzEmpty.hidden = false;
    dzOverlay.hidden = true;
    btnAnalyze.disabled = true;
    btnReset.hidden = true;
    hideStatus();
  }
  btnReset.addEventListener("click", resetFile);

  /* ---------------- predict ---------------- */
  btnAnalyze.addEventListener("click", async () => {
    if (!selectedFile) return;
    const body = new FormData();
    body.append("file", selectedFile);

    btnAnalyze.classList.add("loading");
    btnAnalyze.disabled = true;
    showStatus("info", "Menganalisis gambar dengan model...");

    try {
      const res = await fetch("/api/predict", { method: "POST", body: body });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Prediksi gagal.");
      renderResult(data);
      saveHistory(data);
      showStatus("ok", "Analisis selesai dalam " + data.inference_ms + " ms.");
    } catch (err) {
      showStatus("error", err.message || "Terjadi kesalahan saat prediksi.");
    } finally {
      btnAnalyze.classList.remove("loading");
      btnAnalyze.disabled = false;
    }
  });

  function renderResult(data) {
    const info = data.info || {};
    $("resultLabel").textContent = data.label;
    $("resultScientific").textContent = info.nama_ilmiah || "";
    $("resultSummary").textContent = info.ringkasan || "";

    const pill = $("severityPill");
    pill.textContent = "Tingkat: " + (info.tingkat || "-");
    pill.style.setProperty("--sev", info.warna_tingkat || "#95a5a6");
    $("severityNote").textContent = severityNote(data);

    const pct = data.percent || 0;
    const ring = $("ringFill");
    const circumference = 2 * Math.PI * 52;
    ring.style.stroke = info.warna_tingkat || "var(--brand)";
    ring.style.strokeDasharray = String(circumference);
    ring.style.strokeDashoffset = String(circumference);
    setTimeout(() => {
      ring.style.strokeDashoffset = String(circumference * (1 - Math.min(1, pct / 100)));
    }, 60);
    $("ringValue").textContent = pct.toFixed(1) + "%";

    const bars = $("scoreBars");
    bars.innerHTML = "";
    (data.scores || []).forEach((s, i) => {
      const row = document.createElement("div");
      row.className = "bar-row" + (i === 0 ? " top" : "");
      row.innerHTML =
        '<span class="bar-name"></span>' +
        '<span class="bar-track"><span class="bar-fill"></span></span>' +
        '<span class="bar-value"></span>';
      row.querySelector(".bar-name").textContent = s.label;
      row.querySelector(".bar-value").textContent = s.percent.toFixed(1) + "%";
      bars.appendChild(row);
      requestAnimationFrame(() => {
        row.querySelector(".bar-fill").style.width = Math.max(1.5, s.percent) + "%";
      });
    });

    const meta = $("resultMeta");
    meta.innerHTML = "";
    const rows = [
      ["File", data.filename || "-"],
      ["Input", data.img_size + " x " + data.img_size],
      ["Waktu inferensi", data.inference_ms + " ms"],
      ["Selisih ke urutan 2", data.margin != null ? (data.margin * 100).toFixed(1) + "%" : "-"],
    ];
    rows.forEach(([k, v]) => {
      const dt = document.createElement("dt");
      dt.textContent = k;
      const dd = document.createElement("dd");
      dd.textContent = v;
      meta.appendChild(dt);
      meta.appendChild(dd);
    });

    const care = $("careCols");
    care.innerHTML = "";
    care.appendChild(careColumn("Ciri-ciri", info.ciri_ciri));
    care.appendChild(careColumn("Penyebab", info.penyebab));
    care.appendChild(careColumn("Saran perawatan", info.perawatan));

    hasilSection.hidden = false;
    hasilSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function careColumn(title, items) {
    const col = document.createElement("div");
    col.className = "care-col";
    const h = document.createElement("h5");
    h.textContent = title;
    col.appendChild(h);
    const ul = document.createElement("ul");
    (items && items.length ? items : ["-"]).forEach((t) => {
      const li = document.createElement("li");
      li.textContent = t;
      ul.appendChild(li);
    });
    col.appendChild(ul);
    return col;
  }

  function severityNote(data) {
    const p = data.percent || 0;
    if (p >= 80) return "Model cukup yakin pada hasil ini.";
    if (p >= 60) return "Keyakinan sedang, hasil sebaiknya dikonfirmasi dengan gambar lain.";
    return "Keyakinan rendah. Coba foto lebih dekat dan dengan pencahayaan lebih baik.";
  }

  /* ---------------- riwayat ---------------- */
  function readHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      const list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list : [];
    } catch (e) {
      return [];
    }
  }

  function writeHistory(list) {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, HISTORY_MAX)));
      return true;
    } catch (e) {
      // localStorage penuh (terutama karena thumbnail)
      try {
        localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, 6).map(stripImage)));
        return true;
      } catch (e2) {
        return false;
      }
    }
  }

  function stripImage(item) {
    const c = Object.assign({}, item);
    delete c.thumb;
    return c;
  }

  function saveHistory(data) {
    const list = readHistory();
    list.unshift({
      label: data.label,
      percent: data.percent,
      tingkat: (data.info || {}).tingkat || "-",
      warna: (data.info || {}).warna_tingkat || "#95a5a6",
      thumb: previewDataUrl,
      time: new Date().toISOString(),
    });
    writeHistory(list);
    renderHistory();
  }

  function renderHistory() {
    const list = readHistory();
    const grid = $("historyGrid");
    grid.innerHTML = "";
    $("historyEmpty").hidden = list.length > 0;
    $("riwayatCount").textContent = list.length + " hasil";

    list.forEach((item, idx) => {
      const card = document.createElement("div");
      card.className = "card history-card";

      if (item.thumb) {
        const img = document.createElement("img");
        img.src = item.thumb;
        img.alt = "Thumbnail " + item.label;
        card.appendChild(img);
      }

      const body = document.createElement("div");
      body.className = "history-body";

      const top = document.createElement("div");
      top.className = "history-top";
      const lbl = document.createElement("span");
      lbl.className = "history-label";
      lbl.textContent = item.label;
      const conf = document.createElement("span");
      conf.className = "history-conf";
      conf.textContent = (item.percent != null ? item.percent.toFixed(1) : "-") + "%";
      top.appendChild(lbl);
      top.appendChild(conf);

      const time = document.createElement("span");
      time.className = "history-time";
      time.textContent = formatTime(item.time) + " - " + (item.tingkat || "-");

      const del = document.createElement("button");
      del.className = "history-del";
      del.type = "button";
      del.textContent = "hapus";
      del.addEventListener("click", () => {
        const cur = readHistory();
        cur.splice(idx, 1);
        writeHistory(cur);
        renderHistory();
      });

      body.appendChild(top);
      body.appendChild(time);
      body.appendChild(del);
      card.appendChild(body);
      grid.appendChild(card);
    });
  }

  function formatTime(iso) {
    try {
      return new Date(iso).toLocaleString("id-ID", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch (e) {
      return iso;
    }
  }

  $("btnClearHistory").addEventListener("click", () => {
    if (!confirm("Hapus semua riwayat scan?")) return;
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
  });

  /* ---------------- modal referensi ---------------- */
  const modal = $("typeModal");
  function openTypeModal(label) {
    const t = TYPES[label];
    if (!t) return;
    $("modalTitle").textContent = label;
    $("modalScientific").textContent = t.nama_ilmiah;
    $("modalSummary").textContent = t.ringkasan;
    const cols = $("modalCols");
    cols.innerHTML = "";
    cols.appendChild(careColumn("Ciri-ciri", t.ciri_ciri));
    cols.appendChild(careColumn("Penyebab", t.penyebab));
    cols.appendChild(careColumn("Saran perawatan", t.perawatan));
    modal.hidden = false;
    document.body.style.overflow = "hidden";
  }
  function closeModal() {
    modal.hidden = true;
    document.body.style.overflow = "";
  }

  Array.prototype.forEach.call(document.querySelectorAll(".type-card"), (card) => {
    card.addEventListener("click", () => openTypeModal(card.dataset.type));
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openTypeModal(card.dataset.type);
      }
    });
  });
  $("modalClose").addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => {
    if (e.target.hasAttribute("data-close")) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !modal.hidden) closeModal();
  });

  /* ---------------- status ---------------- */
  function showStatus(kind, text) {
    statusBox.className = "status " + kind;
    statusBox.textContent = text;
    statusBox.hidden = false;
  }
  function hideStatus() {
    statusBox.hidden = true;
    statusBox.textContent = "";
  }

  loadModelInfo();
  renderHistory();
})();
