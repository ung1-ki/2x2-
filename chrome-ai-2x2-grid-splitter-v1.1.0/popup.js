const fileInput = document.getElementById("fileInput");
const splitBtn = document.getElementById("splitBtn");
const clearBtn = document.getElementById("clearBtn");
const resultArea = document.getElementById("result");
const statusText = document.getElementById("status");
const ratioText = document.getElementById("ratio");
const tileTemplate = document.getElementById("tileTemplate");

let currentImageElement = null;

function setStatus(msg) {
  statusText.textContent = msg;
}

function gcd(a, b) {
  while (b !== 0) {
    const t = a % b;
    a = b;
    b = t;
  }
  return Math.abs(a);
}

function ratioToString(w, h) {
  const g = gcd(w, h);
  return `${w / g}:${h / g}`;
}

function setImageFromDataUrl(dataUrl) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("图片加载失败"));
    img.src = dataUrl;
  });
}

function createCanvasFromImage(image) {
  const canvas = document.createElement("canvas");
  canvas.width = image.naturalWidth;
  canvas.height = image.naturalHeight;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(image, 0, 0);
  return { canvas, ctx };
}

function findSplit(imgData, w, h, horizontal) {
  const isX = horizontal;
  const length = isX ? w : h;
  const minPos = Math.floor(length * 0.38);
  const maxPos = Math.ceil(length * 0.62);
  const mid = Math.round(length / 2);
  let bestPos = mid;
  let bestScore = -1;

  for (let p = minPos; p <= maxPos; p++) {
    let total = 0;
    let continuous = 0;

    if (isX) {
      const i1 = p * 4;
      const i2 = (p - 1) * 4;
      for (let y = 0; y < h; y++) {
        const row = y * w * 4;
        const a = row + i1;
        const b = row + i2;
        const d =
          Math.abs(imgData.data[a] - imgData.data[b]) +
          Math.abs(imgData.data[a + 1] - imgData.data[b + 1]) +
          Math.abs(imgData.data[a + 2] - imgData.data[b + 2]);
        const n = d / (255 * 3);
        total += n;
        if (n > 0.12) continuous += 1;
      }
    } else {
      const row1 = p * w * 4;
      const row2 = (p - 1) * w * 4;
      for (let x = 0; x < w; x++) {
        const pos = x * 4;
        const a = row1 + pos;
        const b = row2 + pos;
        const d =
          Math.abs(imgData.data[a] - imgData.data[b]) +
          Math.abs(imgData.data[a + 1] - imgData.data[b + 1]) +
          Math.abs(imgData.data[a + 2] - imgData.data[b + 2]);
        const n = d / (255 * 3);
        total += n;
        if (n > 0.12) continuous += 1;
      }
    }

    const sampleLen = isX ? h : w;
    const mean = total / sampleLen;
    const continuity = isX ? continuous / h : continuous / w;
    const centerPenalty = 0.06 * Math.abs(p - mid) / length;
    const score = mean * (0.65 + continuity * 0.35) - centerPenalty;

    if (score > bestScore) {
      bestScore = score;
      bestPos = p;
    }
  }

  return Math.max(1, Math.min(length - 1, bestPos));
}

function toBlobUrl(canvas) {
  return new Promise((resolve) => {
    canvas.toBlob((blob) => {
      resolve(URL.createObjectURL(blob));
    }, "image/png", 1.0);
  });
}

async function splitImage(img) {
  const { canvas, ctx } = createCanvasFromImage(img);
  const w = canvas.width;
  const h = canvas.height;
  const imgData = ctx.getImageData(0, 0, w, h);

  const splitX = findSplit(imgData, w, h, true);
  const splitY = findSplit(imgData, w, h, false);

  const boxes = [
    { x: 0, y: 0, width: splitX, height: splitY, name: "top-left" },
    { x: splitX, y: 0, width: w - splitX, height: splitY, name: "top-right" },
    { x: 0, y: splitY, width: splitX, height: h - splitY, name: "bottom-left" },
    { x: splitX, y: splitY, width: w - splitX, height: h - splitY, name: "bottom-right" },
  ];

  const out = [];
  for (let i = 0; i < boxes.length; i++) {
    const b = boxes[i];
    const c = document.createElement("canvas");
    c.width = b.width;
    c.height = b.height;
    const cctx = c.getContext("2d");
    cctx.drawImage(canvas, b.x, b.y, b.width, b.height, 0, 0, b.width, b.height);
    const blobUrl = await toBlobUrl(c);
    const ratio = ratioToString(b.width, b.height);
    out.push({
      index: i + 1,
      blobUrl,
      width: b.width,
      height: b.height,
      ratio,
    });
  }

  return { pieces: out, splitX, splitY, sourceSize: { width: w, height: h } };
}

function renderResult({ pieces, sourceSize, splitX, splitY }) {
  resultArea.innerHTML = "";
  ratioText.textContent = `原图: ${sourceSize.width}×${sourceSize.height}，单图分辨率约 ${pieces[0].width}×${pieces[0].height}，比例 ${pieces[0].ratio}，分界线: x=${splitX}, y=${splitY}`;

  for (const piece of pieces) {
    const node = tileTemplate.content.firstElementChild.cloneNode(true);
    const img = node.querySelector("img");
    const btn = node.querySelector("button");
    img.src = piece.blobUrl;
    img.alt = `part-${piece.index}`;

    btn.addEventListener("click", () => {
      const a = document.createElement("a");
      a.href = piece.blobUrl;
      a.download = `panel-${piece.index}_${piece.width}x${piece.height}.png`;
      a.click();
    });

    resultArea.appendChild(node);
  }

  const allButtons = Array.from(document.querySelectorAll(".download"));
  const downloadAll = document.createElement("button");
  downloadAll.textContent = "依次下载全部4张";
  downloadAll.className = "download";
  downloadAll.style.gridColumn = "1 / span 2";
  downloadAll.addEventListener("click", () => {
    allButtons.forEach((btn, index) => {
      setTimeout(() => btn.click(), index * 180);
    });
  });
  resultArea.appendChild(downloadAll);
  setStatus("拆分完成");
}

async function loadFromInput(file) {
  if (!file) return;
  try {
    const dataUrl = await new Promise((res, rej) => {
      const r = new FileReader();
      r.onload = () => res(r.result);
      r.onerror = () => rej(new Error("读取失败"));
      r.readAsDataURL(file);
    });
    currentImageElement = await setImageFromDataUrl(dataUrl);
    splitBtn.disabled = false;
    clearBtn.disabled = false;
    setStatus("图片已加载");
  } catch (err) {
    setStatus(err.message);
  }
}

async function onSplit() {
  if (!currentImageElement) return;
  splitBtn.disabled = true;
  setStatus("正在拆分并分析网格比例...");
  const output = await splitImage(currentImageElement);
  renderResult(output);
  splitBtn.disabled = false;
}

function onClear() {
  currentImageElement = null;
  resultArea.innerHTML = "";
  ratioText.textContent = "";
  splitBtn.disabled = true;
  clearBtn.disabled = true;
  fileInput.value = "";
  setStatus("已清空");
}

fileInput.addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  if (file) {
    loadFromInput(file);
  }
});

splitBtn.addEventListener("click", onSplit);
clearBtn.addEventListener("click", onClear);

const uploadArea = document.querySelector('.upload-area');
uploadArea.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadArea.style.background = 'rgba(255,255,255,0.82)';
});
uploadArea.addEventListener('dragleave', () => {
  uploadArea.style.background = 'rgba(255,255,255,0.58)';
});
uploadArea.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadArea.style.background = 'rgba(255,255,255,0.58)';
  const file = e.dataTransfer?.files?.[0];
  if (file) {
    loadFromInput(file);
  }
});
