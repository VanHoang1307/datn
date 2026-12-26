/* TLU Smart Parking - giao diện quản lý (Bootstrap 5 + Chart.js). */
'use strict';

const state = { user: null, areas: [], cameras: [], areaId: null, timer: null, charts: {} };

// ------------------------------------------------------------------ tiện ích
const $ = (selector, root = document) => root.querySelector(selector);
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtDateTime = (s) => (s ? new Date(s).toLocaleString('vi-VN') : '—');
// Số theo kiểu Việt Nam (dấu phẩy thập phân), ví dụ 34,1
const fmtNum = (v, digits = 1) => Number(v).toLocaleString('vi-VN', { maximumFractionDigits: digits });
const fmtTime = (s) => (s ? new Date(s).toLocaleTimeString('vi-VN') : '—');
const isAdmin = () => state.user?.role === 'admin';
const rowOf = (code) => code.replace(/\d+$/, '');
const fmtMoney = (v) => `${Number(v || 0).toLocaleString('vi-VN')} đ`;

async function api(path, options = {}) {
  const opts = { ...options, headers: { ...(options.headers || {}) } };
  if (opts.body && !(opts.body instanceof FormData)) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(opts.body);
  }
  const response = await fetch(path, opts);
  if (response.status === 401) {
    location.href = '/login';
    throw new Error('Phiên đăng nhập đã hết hạn');
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(errorText(data) || `Lỗi ${response.status}`);
  return data;
}

function errorText(data) {
  if (!data) return '';
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.detail)) return data.detail.map((d) => `${d.loc?.slice(-1)[0]}: ${d.msg}`).join('; ');
  return '';
}

function toast(message, type = 'success') {
  const el = document.createElement('div');
  el.className = `toast align-items-center text-bg-${type} border-0`;
  el.setAttribute('role', 'status');
  el.innerHTML = `<div class="d-flex"><div class="toast-body">${esc(message)}</div>
    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Đóng"></button></div>`;
  $('#toasts').appendChild(el);
  const t = new bootstrap.Toast(el, { delay: 4000 });
  el.addEventListener('hidden.bs.toast', () => el.remove());
  t.show();
}

function showImage(src, title) {
  $('#imageFull').src = src;
  $('#imageTitle').textContent = title || '';
  bootstrap.Modal.getOrCreateInstance('#imageModal').show();
}

function statusBadge(status) {
  const map = {
    occupied: ['danger', 'Có xe'], free: ['success', 'Trống'], unknown: ['secondary', 'Chưa rõ'],
    active: ['success', 'Hoạt động'], inactive: ['secondary', 'Tắt'], error: ['danger', 'Lỗi'],
    near_full: ['warning', 'Gần đầy'], full: ['danger', 'Đầy'], camera_error: ['danger', 'Lỗi camera'],
    admin: ['primary', 'Quản trị viên'], staff: ['info', 'Nhân viên'],
  };
  const [color, text] = map[status] || ['secondary', status];
  return `<span class="badge text-bg-${color}">${esc(text)}</span>`;
}

function chart(id, config) {
  state.charts[id]?.destroy();
  state.charts[id] = new Chart(document.getElementById(id), config);
  return state.charts[id];
}

async function loadLookups() {
  [state.areas, state.cameras] = await Promise.all([api('/api/areas'), api('/api/cameras')]);
  if (!state.areas.some((a) => a.id === state.areaId)) state.areaId = state.areas[0]?.id ?? null;
}

function areaSelect() {
  if (state.areas.length < 2) return '';
  return `<select class="form-select form-select-sm w-auto" id="areaSelect" aria-label="Chọn khu vực">
    ${state.areas.map((a) => `<option value="${a.id}" ${a.id === state.areaId ? 'selected' : ''}>${esc(a.name)}</option>`).join('')}
  </select>`;
}

function bindAreaSelect() {
  $('#areaSelect')?.addEventListener('change', (e) => { state.areaId = Number(e.target.value); route(); });
}

// ------------------------------------------------------------------ Dashboard
async function renderDashboard(view) {
  await loadLookups();
  if (!state.areaId) {
    view.innerHTML = '<div class="empty">Chưa có khu vực bãi đỗ. Hãy chạy <code>python -m app.seed</code> hoặc thêm ở mục Khu vực bãi đỗ.</div>';
    return;
  }
  view.innerHTML = `
  <div class="page-title">
    <div><div class="eyebrow">Trung tâm giám sát</div><h1 id="areaName">—</h1></div>
    <div class="d-flex gap-2 align-items-center">
      <span class="small text-secondary">Cập nhật: <span id="updatedAt">—</span></span>
      ${areaSelect()}
      <button class="btn btn-sm btn-primary" id="detectNow"><i class="bi bi-cpu me-1"></i>Nhận diện ngay</button>
    </div>
  </div>
  <div id="alertArea"></div>
  <div class="row g-3 mb-3">
    <div class="col-6 col-lg-3"><div class="card metric"><div class="label">Tổng vị trí đỗ</div><div class="value" id="mTotal">—</div><div class="foot">vị trí ô tô đang quản lý</div></div></div>
    <div class="col-6 col-lg-3"><div class="card metric"><div class="label">Đang sử dụng</div><div class="value text-busy" id="mOccupied">—</div><div class="foot">vị trí có xe</div></div></div>
    <div class="col-6 col-lg-3"><div class="card metric"><div class="label">Còn trống</div><div class="value text-free" id="mFree">—</div><div class="foot">vị trí có thể đỗ</div></div></div>
    <div class="col-6 col-lg-3"><div class="card metric"><div class="label">Tỷ lệ lấp đầy</div><div class="value" id="mPercent">—</div>
      <div class="progress" role="progressbar" aria-label="Tỷ lệ lấp đầy"><div class="progress-bar" id="mBar" style="width:0"></div></div>
      <div class="foot mt-1">Ngưỡng cảnh báo gần đầy: <span id="mThreshold">—</span></div></div></div>
  </div>
  <div class="row g-3">
    <div class="col-xl-7">
      <div class="card mb-3">
        <div class="card-header">Camera giám sát <span class="meta" id="cameraStatus"></span></div>
        <div class="card-body">
          <div class="camera-frame" id="cameraFrame"><div class="text-secondary small p-4 text-center">Chưa có lần nhận diện nào. Bấm “Nhận diện ngay”.</div></div>
          <div class="small text-secondary mt-2" id="cameraCaption"></div>
        </div>
      </div>
      <div class="card">
        <div class="card-header">Sơ đồ vị trí đỗ <span class="meta" id="slotSummary"></span></div>
        <div class="card-body">
          <div class="slot-map" id="slotMap"></div>
          <div class="legend mt-3"><span><i style="background:var(--tlu-free)"></i>Trống</span><span><i style="background:var(--tlu-busy)"></i>Có xe</span><span><i style="background:var(--tlu-unknown)"></i>Chưa xác định</span><span><i class="held-key"></i>Đang giữ chỗ cho xe vừa vào</span></div>
        </div>
      </div>
    </div>
    <div class="col-xl-5">
      <div class="card mb-3">
        <div class="card-header">Tình trạng sử dụng</div>
        <div class="card-body"><div class="chart-box small"><canvas id="usageChart"></canvas></div></div>
      </div>
      <div class="card mb-3">
        <div class="card-header">Tỷ lệ lấp đầy theo lần nhận diện <span class="meta">40 lần gần nhất</span></div>
        <div class="card-body"><div class="chart-box small"><canvas id="trendChart"></canvas></div></div>
      </div>
      <div class="card mb-3">
        <div class="card-header">Cổng vào/ra, thu phí hôm nay <a class="meta" href="#gate">Mở camera cổng</a></div>
        <div class="card-body pb-2"><div class="gate-mini" id="gateMini"></div></div>
        <table class="table table-sm mb-0"><tbody id="gateRecent"></tbody></table>
      </div>
      <div class="card">
        <div class="card-header">Sự kiện gần đây <a class="meta" href="#history">Xem tất cả</a></div>
        <div class="card-body p-0"><table class="table table-sm mb-0"><thead><tr><th class="ps-3">Giờ</th><th>Vị trí</th><th>Sự kiện</th><th>Độ tin cậy</th></tr></thead><tbody id="eventRows"></tbody></table></div>
      </div>
    </div>
  </div>`;
  bindAreaSelect();
  $('#detectNow').addEventListener('click', detectArea);

  chart('usageChart', {
    type: 'doughnut',
    data: { labels: ['Có xe', 'Trống'], datasets: [{ data: [0, 0], backgroundColor: ['#c2463c', '#2f8a5b'], borderWidth: 0 }] },
    options: { maintainAspectRatio: false, cutout: '68%', plugins: { legend: { position: 'right' } } },
  });
  chart('trendChart', {
    type: 'line',
    data: { labels: [], datasets: [{ label: 'Tỷ lệ lấp đầy (%)', data: [], borderColor: '#23638f', backgroundColor: 'rgba(35,99,143,.12)', fill: true, tension: .25, pointRadius: 2 }] },
    options: { maintainAspectRatio: false, scales: { y: { min: 0, max: 100, ticks: { callback: (v) => `${v}%` } } }, plugins: { legend: { display: false } } },
  });

  await refreshDashboard();
  state.timer = setInterval(refreshDashboard, 5000);
}

async function refreshDashboard() {
  let d, runs, g;
  try {
    [d, runs, g] = await Promise.all([
      api(`/api/dashboard?area_id=${state.areaId}`),
      api(`/api/runs?area_id=${state.areaId}&limit=40`),
      api('/api/gate/summary').catch(() => null),
    ]);
  } catch (e) {
    $('#updatedAt') && ($('#updatedAt').textContent = `lỗi: ${e.message}`);
    return;
  }
  if (!$('#mTotal')) return; // đã chuyển trang

  $('#areaName').textContent = d.area.name;
  $('#updatedAt').textContent = fmtTime(d.updated_at);
  $('#mTotal').textContent = d.total_slots;
  $('#mOccupied').textContent = d.occupied_slots;
  $('#mFree').textContent = d.available_slots;
  $('#mPercent').textContent = `${fmtNum(d.occupancy_percent)}%`;
  $('#mThreshold').textContent = `${d.area.near_full_percent}%`;
  const bar = $('#mBar');
  bar.style.width = `${d.occupancy_percent}%`;
  bar.className = `progress-bar ${d.occupancy_percent >= 100 ? 'bg-danger' : d.occupancy_percent >= d.area.near_full_percent ? 'bg-warning' : ''}`;

  $('#alertArea').innerHTML = d.alerts.map((a) => `
    <div class="alert ${a.level === 'near_full' ? 'alert-warning' : 'alert-danger'} d-flex align-items-center gap-2 py-2">
      <i class="bi bi-exclamation-triangle-fill"></i><div><b>${a.level === 'full' ? 'Bãi đã đầy' : a.level === 'near_full' ? 'Bãi sắp đầy' : 'Lỗi camera'}</b> · ${esc(a.message)} <span class="small opacity-75">(${fmtTime(a.created_at)})</span></div>
    </div>`).join('') + strangerBanner(g);
  updateAlertBadge(d.alerts.length);
  drawGateMini(g);

  $('#cameraStatus').innerHTML = d.camera_status.map((c) => `${esc(c.name)} ${statusBadge(c.status)}`).join(' ');
  const run = d.last_run;
  if (run?.result_image) {
    const src = `/media/${run.result_image}`;
    const frame = $('#cameraFrame');
    if (frame.dataset.src !== src) {
      frame.dataset.src = src;
      frame.innerHTML = `<img src="${esc(src)}" alt="Kết quả nhận diện mới nhất"><span class="tag">ẢNH KẾT QUẢ · ô đỏ: có xe · ô xanh: trống</span>`;
      frame.querySelector('img').addEventListener('click', () => showImage(src, `${run.source_name} · ${fmtDateTime(run.captured_at)}`));
    }
    $('#cameraCaption').textContent = `Nguồn: ${run.source_name} · ${run.car_count} ô tô được phát hiện · suy luận ${Math.round(run.inference_ms)} ms · ${fmtDateTime(run.captured_at)}`;
  }

  const rows = {};
  d.slots.forEach((s) => { (rows[rowOf(s.id)] ||= []).push(s); });
  $('#slotSummary').textContent = `${d.occupied_slots}/${d.total_slots} có xe · ${Object.keys(rows).length} hàng`;
  $('#slotMap').innerHTML = Object.entries(rows).map(([row, slots]) => `
    <div class="slot-row"><span class="row-name">${esc(row)}</span><div class="cells">
      ${slots.map((s) => `<span class="slot-cell ${s.status}${s.held ? ' held' : ''}" title="${esc(s.id)}: ${s.status === 'occupied' ? 'có xe' : s.status === 'free' ? (s.held ? 'trống, đang giữ chỗ cho xe vừa vào' : 'trống') : 'chưa xác định'}"></span>`).join('')}
    </div></div>`).join('');

  const usage = state.charts.usageChart;
  usage.data.datasets[0].data = [d.occupied_slots, d.available_slots];
  usage.update('none');

  const ordered = [...runs].reverse();
  const trend = state.charts.trendChart;
  trend.data.labels = ordered.map((r) => fmtTime(r.captured_at));
  trend.data.datasets[0].data = ordered.map((r) => Math.round((r.occupied_count / Math.max(1, r.occupied_count + r.free_count)) * 1000) / 10);
  trend.update('none');

  $('#eventRows').innerHTML = d.recent_events.length ? d.recent_events.map((e) => `
    <tr><td class="ps-3">${esc(e.time)}</td><td><b>${esc(e.slot)}</b></td>
    <td>${e.event_type === 'occupied' ? '<span class="text-busy">Ô tô vào chỗ</span>' : '<span class="text-free">Ô chuyển sang trống</span>'}</td>
    <td>${e.confidence != null ? `${Math.round(e.confidence * 100)}%` : '—'}</td></tr>`).join('')
    : '<tr><td colspan="4" class="empty">Chưa có sự kiện</td></tr>';
}

async function detectArea() {
  const button = $('#detectNow');
  const cameras = state.cameras.filter((c) => c.area_id === state.areaId && c.status !== 'inactive');
  if (!cameras.length) return toast('Khu vực này chưa có camera đang hoạt động', 'warning');
  button.disabled = true;
  button.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Đang nhận diện...';
  try {
    for (const camera of cameras) {
      const run = await api(`/api/cameras/${camera.id}/detect`, { method: 'POST' });
      toast(`${camera.name}: ${run.car_count} ô tô, ${run.occupied_count} ô có xe, ${run.free_count} ô trống`);
    }
    await refreshDashboard();
  } catch (e) {
    toast(e.message, 'danger');
  } finally {
    button.disabled = false;
    button.innerHTML = '<i class="bi bi-cpu me-1"></i>Nhận diện ngay';
  }
}

function updateAlertBadge(count) {
  const badge = $('#alertBadge');
  badge.textContent = count;
  badge.classList.toggle('d-none', !count);
}

// ------------------------------------------------------------------ Cổng vào/ra (nhận diện biển số)
const GATE_STATUS = { registered: ['success', 'Xe đã đăng ký'], stranger: ['danger', 'Xe lạ'], unreadable: ['secondary', 'Không đọc được'] };
const GATE_THEAD = '<thead><tr><th class="ps-3">Thời gian</th><th>Ảnh</th><th>Hướng</th><th>Biển số</th><th>Kết quả</th><th>Chủ xe</th><th>Độ tin cậy</th><th>Ô gợi ý / phí</th><th>Ghi chú</th><th></th></tr></thead>';
const FEE_STATUS = { unpaid: ['warning', 'Chờ thu'], paid: ['success', 'Đã thu'], free: ['secondary', 'Miễn phí'] };
const feeBadge = (s) => `<span class="badge text-bg-${FEE_STATUS[s]?.[0] ?? 'secondary'}">${esc(FEE_STATUS[s]?.[1] ?? s)}</span>`;
const gateExtra = (e) => (e.guide ? `<span class="text-nowrap"><i class="bi bi-signpost-split text-primary"></i> ô <b>${esc(e.guide.slot)}</b></span>`
  : e.fee ? `<span class="text-nowrap">${fmtMoney(e.fee.amount)} ${feeBadge(e.fee.status)}</span>` : '—');
const gateBadge = (s) => `<span class="badge text-bg-${GATE_STATUS[s]?.[0] ?? 'secondary'}">${esc(GATE_STATUS[s]?.[1] ?? s)}</span>`;
const dirLabel = (d) => (d === 'in' ? '<span class="dir in"><i class="bi bi-box-arrow-in-right"></i> Vào</span>'
  : '<span class="dir out"><i class="bi bi-box-arrow-right"></i> Ra</span>');
const plateTag = (e, size = 'sm') => (e.plate_number ? `<span class="plate ${size}">${esc(e.plate_number)}</span>` : '<span class="text-secondary">—</span>');
const pctText = (v) => (v != null ? `${Math.round(v * 100)}%` : '—');
const registerButton = (e, text = '') => (isAdmin() && e.status === 'stranger' && e.plate_number
  ? `<button class="btn btn-sm btn-outline-primary" data-register="${esc(e.plate_number)}" title="Đăng ký ô tô này"><i class="bi bi-person-plus"></i>${text}</button>` : '');

function gateRow(e) {
  return `<tr class="${e.status === 'stranger' ? 'table-danger' : ''}">
    <td class="ps-3 text-nowrap">${fmtDateTime(e.time)}</td>
    <td>${e.result_image ? `<img class="thumb" src="/media/${esc(e.result_image)}" alt="Ảnh lượt ${e.id}" data-title="${esc(e.plate_number || 'Không đọc được biển số')} · ${fmtDateTime(e.time)}" loading="lazy">` : '—'}</td>
    <td>${dirLabel(e.direction)}</td><td>${plateTag(e)}</td><td>${gateBadge(e.status)}</td>
    <td>${e.vehicle ? `${esc(e.vehicle.owner_name)} <span class="small text-secondary">· ${esc(OWNER_TYPES[e.vehicle.owner_type] ?? '')}</span>` : '—'}</td>
    <td>${pctText(e.confidence)}</td><td>${gateExtra(e)}</td><td class="small text-secondary">${esc(e.note ?? '')}</td>
    <td class="text-end pe-3">${registerButton(e)}</td></tr>`;
}

function bindGateTable(tbody) {
  tbody.addEventListener('click', (ev) => {
    if (ev.target.matches('img.thumb')) showImage(ev.target.src, ev.target.dataset.title);
    const button = ev.target.closest('button[data-register]');
    if (button) openForm('vehicles', null, { plate_number: button.dataset.register, owner_type: 'guest' });
  });
}

function strangerBanner(g) {
  const e = g?.last_stranger;
  if (!e || Date.now() - new Date(e.time).getTime() > 15 * 60 * 1000) return '';
  return `<div class="alert alert-danger d-flex align-items-center gap-2 py-2">
    <i class="bi bi-exclamation-octagon-fill"></i><div><b>Xe lạ</b> · biển số <span class="plate sm">${esc(e.plate_number)}</span>
    ${e.direction === 'in' ? 'vào' : 'ra'} ${esc(e.gate.toLowerCase())} lúc ${fmtTime(e.time)}, chưa có trong danh sách ô tô đăng ký.
    <a href="#gate" class="alert-link">Xem</a></div></div>`;
}

function drawGateMini(g) {
  if (!$('#gateMini')) return;
  if (!g) { $('#gateMini').innerHTML = '<div class="text-secondary small" style="grid-column:1/-1">Chưa có dữ liệu cổng</div>'; return; }
  const cell = (n, label, cls = '') => `<div><div class="n ${cls}">${n}</div><div class="l">${label}</div></div>`;
  $('#gateMini').innerHTML = cell(g.today.in, 'lượt vào') + cell(g.today.out, 'lượt ra')
    + cell(g.today.stranger, 'xe lạ', g.today.stranger ? 'text-busy' : '') + cell(g.inside_count, 'đang trong bãi')
    + cell(`${fmtNum((g.fee_today || 0) / 1000, 0)}k`, 'đồng đã thu');
  $('#gateRecent').innerHTML = g.recent.length ? g.recent.slice(0, 5).map((e) => `
    <tr class="${e.status === 'stranger' ? 'table-danger' : ''}"><td class="ps-3">${fmtTime(e.time)}</td><td>${dirLabel(e.direction)}</td>
    <td>${plateTag(e)}</td><td>${gateBadge(e.status)}</td></tr>`).join('')
    : '<tr><td class="empty">Chưa có lượt xe qua cổng</td></tr>';
}

async function renderGate(view) {
  view.innerHTML = `
  <div class="page-title"><div><div class="eyebrow">Giám sát</div><h1>Cổng vào/ra · nhận diện biển số</h1></div>
    <span class="small text-secondary" id="gateModel"></span></div>
  <div class="row g-3 mb-3" id="gateCards"></div>
  <div class="row g-3">
    <div class="col-xl-7"><div class="card h-100">
      <div class="card-header">Camera cổng <span class="meta">đọc biển số → đối chiếu ô tô → xe vào: gợi ý chỗ trống · xe ra: tính phí</span></div>
      <div class="card-body">
        <div class="d-flex flex-wrap gap-2 align-items-center mb-3">
          <div class="btn-group" role="group" aria-label="Hướng xe">
            <input type="radio" class="btn-check" name="gateDir" id="dirIn" value="in" checked><label class="btn btn-sm btn-outline-primary" for="dirIn"><i class="bi bi-box-arrow-in-right me-1"></i>Xe vào</label>
            <input type="radio" class="btn-check" name="gateDir" id="dirOut" value="out"><label class="btn btn-sm btn-outline-primary" for="dirOut"><i class="bi bi-box-arrow-right me-1"></i>Xe ra</label>
          </div>
          <input class="form-control form-control-sm w-auto" type="file" id="gateFile" accept="image/*" aria-label="Chọn ảnh xe ở cổng">
          <button class="btn btn-sm btn-primary" id="gateUpload"><i class="bi bi-upload me-1"></i>Nhận diện ảnh đã chọn</button>
          <button class="btn btn-sm btn-outline-secondary" id="gateDemo"><i class="bi bi-camera me-1"></i>Ảnh camera mô phỏng</button>
        </div>
        <div class="camera-frame" id="gateFrame"><div class="text-secondary small p-4 text-center">Chọn ảnh xe ở cổng rồi bấm “Nhận diện ảnh đã chọn”, hoặc dùng ảnh camera mô phỏng.</div></div>
        <div class="small text-secondary mt-2" id="gateCaption"></div>
      </div></div></div>
    <div class="col-xl-5"><div class="card h-100"><div class="card-header">Kết quả nhận diện</div>
      <div class="card-body" id="gateResult"><div class="empty">Chưa có lượt nhận diện trong phiên này</div></div></div></div>
    <div class="col-12"><div class="card"><div class="card-header">Lượt xe gần đây <a class="meta" href="#history" id="gateHistoryLink">Xem toàn bộ lịch sử</a></div>
      <div class="table-wrap"><table class="table table-sm table-hover align-middle mb-0">${GATE_THEAD}<tbody id="gateRows"></tbody></table></div></div></div>
  </div>`;
  $('#gateUpload').addEventListener('click', () => gateRecognize(true));
  $('#gateDemo').addEventListener('click', () => gateRecognize(false));
  $('#gateHistoryLink').addEventListener('click', () => { state.historyTab = 'gate'; });
  bindGateTable($('#gateRows'));
  $('#gateResult').addEventListener('click', (ev) => {
    const button = ev.target.closest('button[data-register]');
    if (button) openForm('vehicles', null, { plate_number: button.dataset.register, owner_type: 'guest' });
    const pay = ev.target.closest('button[data-pay]');
    if (pay) payFee(pay, refreshGate);
  });
  await refreshGate();
}

async function refreshGate() {
  const [s, events] = await Promise.all([api('/api/gate/summary'), api('/api/gate/events?limit=30')]);
  if (!$('#gateCards')) return;
  const card = (label, value, foot, cls = '') => `<div class="col-6 col-lg-3"><div class="card metric"><div class="label">${label}</div><div class="value ${cls}">${value}</div><div class="foot">${foot}</div></div></div>`;
  $('#gateCards').innerHTML = card('Lượt vào hôm nay', s.today.in, 'xe qua cổng vào')
    + card('Lượt ra hôm nay', s.today.out, 'xe qua cổng ra')
    + card('Xe lạ hôm nay', s.today.stranger, 'biển số chưa đăng ký', s.today.stranger ? 'text-busy' : '')
    + card('Đang trong bãi', s.inside_count, 'theo lượt vào/ra qua cổng');
  $('#gateModel').innerHTML = s.model_ready ? '<i class="bi bi-check-circle text-free me-1"></i>Mô hình biển số sẵn sàng'
    : '<i class="bi bi-x-circle text-danger me-1"></i>Chưa có mô hình biển số (chạy tools/train_plates.py)';
  $('#gateRows').innerHTML = events.length ? events.map((e) => gateRow(e)).join('')
    : '<tr><td colspan="10" class="empty">Chưa có lượt xe qua cổng</td></tr>';
}

function showGateResult(e) {
  if (e.result_image) {
    const src = `/media/${e.result_image}`;
    $('#gateFrame').innerHTML = `<img src="${esc(src)}" alt="Ảnh camera cổng đã nhận diện"><span class="tag">ẢNH KẾT QUẢ · khung xanh: đọc được biển số</span>`;
    $('#gateFrame img').addEventListener('click', () => showImage(src, `${e.plate_number || 'Không đọc được'} · ${fmtDateTime(e.time)}`));
  }
  $('#gateCaption').textContent = `Nguồn: ${e.source_name} · tìm thấy ${e.plates.length} biển số · suy luận ${Math.round(e.inference_ms)} ms · ${fmtDateTime(e.time)}`;
  const others = e.plates.filter((p) => p.text && p.text !== e.plate_number);
  $('#gateResult').innerHTML = `
    <div class="small text-secondary mb-2">${dirLabel(e.direction)} · ${esc(e.gate)} · ${fmtTime(e.time)}</div>
    <div class="mb-2">${e.plate_number ? `<span class="plate lg">${esc(e.plate_number)}</span>` : '<span class="fs-5 text-secondary">Không đọc được biển số</span>'}</div>
    <div class="mb-3">${gateBadge(e.status)} <span class="small text-secondary ms-2">độ tin cậy ${pctText(e.confidence)}</span></div>
    ${e.status === 'stranger' ? `<div class="alert alert-danger py-2"><i class="bi bi-exclamation-octagon-fill me-1"></i><b>Cảnh báo xe lạ:</b> biển số chưa có trong danh sách ô tô đăng ký. Nhân viên cần kiểm tra trước khi cho xe ${e.direction === 'in' ? 'vào' : 'ra'}.</div>` : ''}
    ${e.vehicle ? `<table class="table table-sm mb-2"><tbody>
      <tr><td>Chủ xe</td><td class="fw-semibold">${esc(e.vehicle.owner_name)}</td></tr>
      <tr><td>Đối tượng</td><td>${esc(OWNER_TYPES[e.vehicle.owner_type] ?? e.vehicle.owner_type)}</td></tr>
      <tr><td>Biển số đăng ký</td><td>${esc(e.vehicle.plate_number)}</td></tr></tbody></table>` : ''}
    ${e.note ? `<div class="small text-secondary">${esc(e.note)}</div>` : ''}
    ${others.length ? `<div class="small text-secondary mt-1">Biển số khác trong ảnh: ${others.map((p) => esc(p.text)).join(', ')}</div>` : ''}
    <div class="mt-2">${registerButton(e, ' Đăng ký ô tô này')}</div>
    ${e.direction === 'in' ? (e.guide ? guideBlock(e.guide) : '<div class="alert alert-warning py-2 mt-3 mb-0"><i class="bi bi-p-circle me-1"></i>Bãi không còn ô trống để gợi ý.</div>')
    : (e.fee ? feeBlock(e.fee) : '<div class="alert alert-secondary py-2 mt-3 mb-0"><i class="bi bi-cash-coin me-1"></i>Không đọc được biển số: nhân viên tính phí thủ công.</div>')}`;
  if (e.guide) loadGuideFrame($('#guideFrame'), [{ points: e.guide.route, label: e.guide.slot }]);
}

// ------------------------------------------------------------------ Điều hướng tới chỗ trống: vẽ đường đi trên ảnh camera
const TURN_ICON = { straight: 'bi-arrow-up', right: 'bi-arrow-90deg-right', left: 'bi-arrow-90deg-left' };

function routeSvg(board, routes) {
  const [w, h] = board.frame;
  const P = (p) => `${(p[0] * w).toFixed(1)},${(p[1] * h).toFixed(1)}`;
  const [ex, ey] = board.entrance.point;
  return `<svg class="route-layer" viewBox="0 0 ${w} ${h}" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
    ${routes.map((r) => {
    const pts = r.points.map(P).join(' ');
    const [tx, ty] = r.points[r.points.length - 1];
    return `<polyline class="route-casing" points="${pts}"/><polyline class="route-line" points="${pts}"/>
      <circle class="route-target" cx="${tx * w}" cy="${ty * h}" r="20"/>
      ${r.label ? `<text class="route-label" x="${tx * w}" y="${ty * h - 28}" text-anchor="middle">${esc(r.label)}</text>` : ''}`;
  }).join('')}
    <g class="route-gate"><circle cx="${ex * w}" cy="${ey * h}" r="15"/><text x="${ex * w - 24}" y="${ey * h + 9}" text-anchor="end">${esc(board.entrance.label)}</text></g>
  </svg>`;
}

function guideFrameHtml(board, routes, tag) {
  if (!board.camera_image) return '<div class="text-secondary small p-4 text-center">Chưa có ảnh camera bãi đỗ. Bấm “Nhận diện ngay” ở Tổng quan.</div>';
  return `<img src="/media/${esc(board.camera_image)}" alt="Đường đi từ cổng tới ô trống trên ảnh camera bãi đỗ">${routeSvg(board, routes)}
    <span class="tag">${esc(tag)}</span>`;
}

async function loadGuideFrame(el, routes) {
  if (!el) return;
  try {
    const board = await api('/api/guide/board');
    el.innerHTML = guideFrameHtml(board, routes, 'ĐƯỜNG ĐI · từ cổng tới ô gợi ý');
    el.querySelector('img')?.addEventListener('click', (ev) => showImage(ev.target.src, 'Ảnh camera bãi đỗ'));
  } catch (err) { el.innerHTML = `<div class="text-secondary small p-3">${esc(err.message)}</div>`; }
}

function guideBlock(g) {
  return `<div class="guide-box mt-3">
    <div class="d-flex align-items-center gap-2 mb-2"><i class="bi bi-signpost-split"></i><b>Điều hướng tới chỗ trống</b></div>
    <div class="mb-2">Mời xe vào ô <span class="slot-badge">${esc(g.slot)}</span> <span class="small text-secondary">(giữ chỗ cho xe này)</span></div>
    <ol class="steps">${g.steps.map((s) => `<li>${esc(s)}</li>`).join('')}</ol>
    <div class="camera-frame" id="guideFrame"><div class="text-secondary small p-4 text-center">Đang vẽ đường đi...</div></div></div>`;
}

// ------------------------------------------------------------------ Thu phí
function feeBlock(f) {
  return `<div class="fee-box mt-3">
    <div class="d-flex justify-content-between align-items-start">
      <div><div class="small text-secondary">Phí gửi xe · ${esc(f.category_text)}</div><div class="fee-amount">${fmtMoney(f.amount)}</div></div>${feeBadge(f.status)}</div>
    <div class="small text-secondary">Vào ${f.entered_at ? fmtDateTime(f.entered_at) : '—'} · ra ${fmtTime(f.exited_at)} · đỗ ${esc(f.duration_text)}</div>
    ${f.note ? `<div class="small text-secondary">${esc(f.note)}</div>` : ''}
    ${f.status === 'unpaid' ? `<button class="btn btn-success mt-2" data-pay="${f.id}"><i class="bi bi-cash-coin me-1"></i>Đã thu ${fmtMoney(f.amount)}</button>` : ''}</div>`;
}

async function payFee(button, after) {
  button.disabled = true;
  try {
    const f = await api(`/api/fees/${button.dataset.pay}/pay`, { method: 'POST' });
    toast(`Đã thu ${fmtMoney(f.amount)} của xe ${f.plate_number}`);
    const box = button.closest('.fee-box');
    if (box) box.outerHTML = feeBlock(f);
    await after?.();
  } catch (err) { toast(err.message, 'danger'); button.disabled = false; }
}

async function renderFees(view) {
  view.innerHTML = `
  <div class="page-title"><div><div class="eyebrow">Giám sát</div><h1>Thu phí gửi xe</h1></div>
    <span class="small text-secondary">Phiếu thu tạo tự động khi xe ra cổng: ghép với lượt vào cùng biển số, tính theo bảng giá của đối tượng.</span></div>
  <div class="row g-3 mb-3" id="feeCards"></div>
  <div class="row g-3">
    <div class="col-xl-8"><div class="card h-100"><div class="card-header"><span>Phiếu thu</span>
      <div class="d-flex gap-2">
        <input class="form-control form-control-sm" id="feeSearch" placeholder="Lọc theo biển số" style="width:180px">
        <select class="form-select form-select-sm w-auto" id="feeStatus"><option value="">Mọi trạng thái</option><option value="unpaid">Chờ thu</option><option value="paid">Đã thu</option><option value="free">Miễn phí</option></select>
      </div></div>
      <div class="table-wrap"><table class="table table-sm table-hover align-middle mb-0">
        <thead><tr><th class="ps-3">Giờ ra</th><th>Biển số</th><th>Đối tượng</th><th>Thời gian đỗ</th><th class="text-end">Số tiền</th><th>Trạng thái</th><th></th></tr></thead>
        <tbody id="feeRows"></tbody></table></div></div></div>
    <div class="col-xl-4">
      <div class="card mb-3"><div class="card-header">Doanh thu 7 ngày <span class="meta">theo ngày thu tiền</span></div>
        <div class="card-body"><div class="chart-box small"><canvas id="revenueChart"></canvas></div></div></div>
      <div class="card"><div class="card-header">Bảng giá theo đối tượng ${isAdmin() ? '<span class="meta">bấm bút chì để sửa</span>' : '<span class="meta">chỉ quản trị viên được sửa</span>'}</div>
        <div class="table-wrap"><table class="table table-sm align-middle mb-0"><thead><tr><th class="ps-3">Đối tượng</th><th>Giá</th><th></th></tr></thead><tbody id="rateRows"></tbody></table></div></div>
    </div>
    <div class="col-12"><div class="card"><div class="card-header">Xe đang trong bãi <span class="meta">phí tạm tính nếu ra bây giờ</span></div>
      <div class="table-wrap"><table class="table table-sm align-middle mb-0"><thead><tr><th class="ps-3">Biển số</th><th>Đối tượng</th><th>Chủ xe</th><th>Vào lúc</th><th>Đã đỗ</th><th class="text-end pe-3">Phí tạm tính</th></tr></thead><tbody id="insideRows"></tbody></table></div></div></div>
  </div>`;
  let rows = [];
  let rates = [];
  const drawRows = () => {
    const q = $('#feeSearch').value.replace(/[^0-9a-z]/gi, '').toUpperCase();
    const st = $('#feeStatus').value;
    const shown = rows.filter((f) => (!q || (f.plate_number || '').replace(/[^0-9A-Z]/g, '').includes(q)) && (!st || f.status === st));
    $('#feeRows').innerHTML = shown.length ? shown.map((f) => `<tr class="${f.status === 'unpaid' ? 'table-warning' : ''}">
      <td class="ps-3 text-nowrap">${fmtDateTime(f.exited_at)}</td><td><span class="plate sm">${esc(f.plate_number)}</span></td>
      <td>${esc(f.category_text.replace(' (chưa đăng ký)', ''))}${f.owner_name ? `<div class="small text-secondary">${esc(f.owner_name)}</div>` : ''}</td>
      <td>${esc(f.duration_text)}<div class="small text-secondary">${f.entered_at ? `vào ${fmtDateTime(f.entered_at)}` : esc(f.note ?? '')}</div></td>
      <td class="text-end fw-semibold text-nowrap">${fmtMoney(f.amount)}</td>
      <td>${feeBadge(f.status)}${f.collected_by ? `<div class="small text-secondary text-nowrap">${esc(f.collected_by)} · ${fmtTime(f.paid_at)}</div>` : ''}</td>
      <td class="text-end pe-3">${f.status === 'unpaid' ? `<button class="btn btn-sm btn-success text-nowrap" data-pay="${f.id}"><i class="bi bi-cash-coin me-1"></i>Đã thu</button>` : ''}</td></tr>`).join('')
      : '<tr><td colspan="7" class="empty">Chưa có phiếu thu phù hợp</td></tr>';
  };
  const rateText = (r) => (r.is_free ? '<span class="text-free fw-semibold">Miễn phí</span>'
    : `${fmtMoney(r.base_fee)} / ${r.base_hours} giờ đầu, +${fmtMoney(r.extra_hour_fee)}/giờ${r.daily_cap ? `, tối đa ${fmtMoney(r.daily_cap)}/ngày` : ''}${r.grace_minutes ? `<div class="small text-secondary">Miễn phí nếu ra trong ${r.grace_minutes} phút</div>` : ''}`);
  const load = async () => {
    const [s, list, r] = await Promise.all([api('/api/fees/summary?days=7'), api('/api/fees?limit=300'), api('/api/fees/rates')]);
    if (!$('#feeCards')) return;
    rows = list;
    rates = r;
    const card = (label, value, foot, cls = '') => `<div class="col-6 col-lg-3"><div class="card metric"><div class="label">${label}</div><div class="value ${cls}">${value}</div><div class="foot">${foot}</div></div></div>`;
    $('#feeCards').innerHTML = card('Đã thu hôm nay', fmtMoney(s.today.collected), `${s.today.paid_count} phiếu đã thu`, 'text-free')
      + card('Chờ thu', fmtMoney(s.unpaid.amount), `${s.unpaid.count} phiếu chưa thu`, s.unpaid.count ? 'text-warning' : '')
      + card('Lượt miễn phí hôm nay', s.today.free_count, `trên ${s.today.exits} phiếu lập hôm nay`)
      + card('Xe đang trong bãi', s.inside.length, `phí tạm tính ${fmtMoney(s.inside_quote_total)}`);
    drawRows();
    $('#rateRows').innerHTML = rates.map((x) => `<tr><td class="ps-3">${esc(x.category_text)}</td><td class="small">${rateText(x)}</td>
      <td class="text-end pe-3">${isAdmin() ? `<button class="btn btn-sm btn-outline-secondary" data-rate="${x.id}" title="Sửa bảng giá"><i class="bi bi-pencil"></i></button>` : ''}</td></tr>`).join('');
    $('#insideRows').innerHTML = s.inside.length ? s.inside.map((x) => `<tr><td class="ps-3"><span class="plate sm">${esc(x.plate_number)}</span></td>
      <td>${esc(x.category_text)}</td><td>${esc(x.owner_name ?? '—')}</td><td class="text-nowrap">${fmtDateTime(x.since)}</td><td>${esc(x.duration_text)}</td>
      <td class="text-end pe-3 fw-semibold">${x.quote ? fmtMoney(x.quote) : '<span class="text-free">Miễn phí</span>'}</td></tr>`).join('')
      : '<tr><td colspan="6" class="empty">Không có xe nào trong bãi</td></tr>';
    const c = state.charts.revenueChart || chart('revenueChart', {
      type: 'bar',
      data: { labels: [], datasets: [{ label: 'Doanh thu (đ)', data: [], backgroundColor: '#2f8a5b', borderRadius: 3 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => fmtMoney(ctx.parsed.y) } } },
        scales: { y: { beginAtZero: true, suggestedMax: 50000, ticks: { precision: 0, callback: (v) => `${fmtNum(v / 1000, 0)}k` } } } },
    });
    c.data.labels = s.by_day.map((d) => d.day.slice(8, 10) + '/' + d.day.slice(5, 7));
    c.data.datasets[0].data = s.by_day.map((d) => d.amount);
    c.update('none');
  };
  $('#feeSearch').addEventListener('input', drawRows);
  $('#feeStatus').addEventListener('change', drawRows);
  $('#feeRows').addEventListener('click', (ev) => {
    const pay = ev.target.closest('button[data-pay]');
    if (pay) payFee(pay, load);
  });
  $('#rateRows').addEventListener('click', (ev) => {
    const b = ev.target.closest('button[data-rate]');
    if (b) openForm('rates', rates.find((r) => r.id === b.dataset.rate));
  });
  await load();
  state.timer = setInterval(load, 10000);
}

// ------------------------------------------------------------------ Bảng chỉ dẫn (màn hình đặt ở cổng)
async function renderGuide(view) {
  view.innerHTML = `
  <div class="page-title"><div><div class="eyebrow">Điều hướng</div><h1>Bảng chỉ dẫn chỗ trống</h1></div>
    <div class="d-flex gap-2">
      <button class="btn btn-sm btn-primary" id="guideNext"><i class="bi bi-signpost-split me-1"></i>Gợi ý chỗ cho xe tiếp theo</button>
      <button class="btn btn-sm btn-outline-secondary" id="guideFull"><i class="bi bi-arrows-fullscreen me-1"></i>Toàn màn hình</button>
    </div></div>
  <div class="guide-board" id="guideBoard"><div class="empty">Đang tải...</div></div>`;
  $('#guideFull').addEventListener('click', () => $('#guideBoard').requestFullscreen?.());
  $('#guideNext').addEventListener('click', async () => {
    try {
      const g = await api('/api/guide/suggest', { method: 'POST' });
      toast(`Mời xe tiếp theo vào ô ${g.slot}`);
      await drawBoard(g);
    } catch (err) { toast(err.message, 'danger'); }
  });
  await drawBoard();
  state.timer = setInterval(() => drawBoard(), 5000);
}

async function drawBoard(fresh) {
  const b = await api('/api/guide/board');
  const el = $('#guideBoard');
  if (!el) return;
  if (!b.area) { el.innerHTML = '<div class="empty">Chưa có khu vực bãi đỗ</div>'; return; }
  const latest = fresh || b.recent.find((r) => Date.now() - new Date(r.time).getTime() < b.hold_minutes * 60000 && r.slot_status === 'free');
  const show = latest || b.next;
  const lanes = b.lanes.map((l) => `<div class="lane ${l.available > 0 ? '' : 'full'}">
      <div class="arrows">${l.turns.slice(1).map((t) => `<i class="bi ${TURN_ICON[t]}"></i>`).join('<i class="bi bi-dot"></i>')}</div>
      <div class="name">${esc(l.name.replace('làn', 'Làn'))}<div class="rows">hàng ${esc(l.rows.join(', '))}</div></div>
      <div class="count">${l.available > 0 ? l.available : 'HẾT'}<span>${l.available > 0 ? 'chỗ trống' : 'chỗ'}</span></div></div>`).join('');
  el.innerHTML = `
    <div class="board-head">
      <div><div class="board-eyebrow">${esc(b.entrance.label)} · ${esc(b.area.name)}</div>
        <div class="board-total"><b>${b.available}</b> chỗ trống <span>/ ${b.total} vị trí</span></div></div>
      <div class="board-next">${show ? `<div class="board-eyebrow">${latest?.plate_number ? `Xe ${esc(latest.plate_number)}` : latest ? 'Xe tiếp theo' : 'Gợi ý cho xe tiếp theo'}</div>
        <div>mời vào ô <span class="slot-badge xl">${esc(show.slot)}</span></div>` : '<div class="board-total"><b>HẾT CHỖ</b></div>'}</div>
    </div>
    <div class="row g-3">
      <div class="col-xl-5"><div class="lanes">${lanes}</div>
        <div class="small board-note mt-2">Mũi tên: hướng rẽ từ cổng tới đầu làn. Thứ tự làn: gần cổng trước. Ô vừa gợi ý được giữ ${b.hold_minutes} phút.</div></div>
      <div class="col-xl-7">
        <div class="camera-frame" id="boardFrame">${guideFrameHtml(b, show ? [{ points: show.route, label: show.slot }] : [], show ? `ĐƯỜNG ĐI TỚI Ô ${show.slot}` : 'BÃI ĐÃ ĐẦY')}</div>
        ${show ? `<ol class="steps board-steps mt-2">${show.steps.map((s) => `<li>${esc(s)}</li>`).join('')}</ol>` : ''}
      </div>
    </div>
    <div class="board-recent mt-3"><div class="board-eyebrow mb-1">Gợi ý gần đây</div>
      ${b.recent.length ? b.recent.map((r) => `<span class="recent-item">${fmtTime(r.time)} · ${r.plate_number ? `<span class="plate sm">${esc(r.plate_number)}</span>` : 'xe không qua camera cổng'} → <b>${esc(r.slot)}</b>
        <span class="small">${r.slot_status === 'occupied' ? '(đã có xe)' : ''}</span></span>`).join('') : '<span class="small">Chưa có lượt gợi ý</span>'}</div>`;
}

async function gateRecognize(useFile) {
  const body = new FormData();
  body.append('direction', document.querySelector('input[name=gateDir]:checked').value);
  if (useFile) {
    const file = $('#gateFile').files[0];
    if (!file) return toast('Hãy chọn ảnh xe trước', 'warning');
    body.append('file', file);
  }
  const buttons = [$('#gateUpload'), $('#gateDemo')];
  buttons.forEach((b) => { b.disabled = true; });
  const old = $('#gateResult').innerHTML;
  $('#gateResult').innerHTML = '<div class="empty"><span class="spinner-border spinner-border-sm me-2"></span>Đang nhận diện biển số...</div>';
  try {
    const e = await api('/api/gate/recognize', { method: 'POST', body });
    if (!$('#gateResult')) return;
    showGateResult(e);
    if (e.status === 'stranger') toast(`Cảnh báo: xe lạ ${e.plate_number}`, 'danger');
    else if (e.status === 'registered') toast(`${e.direction === 'in' ? 'Xe vào' : 'Xe ra'}: ${e.plate_number} · ${e.vehicle.owner_name}`);
    else toast('Không đọc được biển số, nhân viên kiểm tra thủ công', 'warning');
    await refreshGate();
  } catch (err) {
    if ($('#gateResult')) $('#gateResult').innerHTML = old;
    toast(err.message, 'danger');
  } finally {
    buttons.forEach((b) => { b.disabled = false; });
  }
}

// ------------------------------------------------------------------ Lịch sử
async function renderHistory(view) {
  await loadLookups();
  view.innerHTML = `
  <div class="page-title"><div><div class="eyebrow">Tra cứu</div><h1>Lịch sử hoạt động bãi xe</h1></div>${areaSelect()}</div>
  <ul class="nav nav-tabs mb-3" role="tablist">
    <li class="nav-item"><button class="nav-link active" data-bs-toggle="tab" data-bs-target="#tabEvents" type="button">Sự kiện ô đỗ</button></li>
    <li class="nav-item"><button class="nav-link" data-bs-toggle="tab" data-bs-target="#tabRuns" type="button">Lần nhận diện</button></li>
    <li class="nav-item"><button class="nav-link" data-bs-toggle="tab" data-bs-target="#tabGate" type="button" id="tabGateButton">Lượt xe vào/ra</button></li>
  </ul>
  <div class="tab-content">
    <div class="tab-pane fade show active" id="tabEvents">
      <div class="card"><div class="card-header">
        <span>500 sự kiện gần nhất</span>
        <div class="d-flex gap-2">
          <input class="form-control form-control-sm" id="eventSearch" placeholder="Lọc theo mã ô, ví dụ C12" style="width:200px">
          <select class="form-select form-select-sm w-auto" id="eventType"><option value="">Tất cả</option><option value="occupied">Ô tô vào chỗ</option><option value="freed">Ô chuyển sang trống</option></select>
        </div></div>
        <div class="table-wrap"><table class="table table-sm table-hover mb-0"><thead><tr><th class="ps-3">Thời gian</th><th>Vị trí</th><th>Sự kiện</th><th>Độ tin cậy</th><th>Lần nhận diện</th></tr></thead><tbody id="eventTable"></tbody></table></div>
      </div>
    </div>
    <div class="tab-pane fade" id="tabRuns">
      <div class="card"><div class="card-header">200 lần nhận diện gần nhất <span class="meta">bấm ảnh để phóng to</span></div>
        <div class="table-wrap"><table class="table table-sm table-hover align-middle mb-0"><thead><tr><th class="ps-3">#</th><th>Ảnh</th><th>Thời gian</th><th>Camera</th><th>Nguồn</th><th>Ô tô</th><th>Có xe</th><th>Trống</th><th>Suy luận</th></tr></thead><tbody id="runTable"></tbody></table></div>
      </div>
    </div>
    <div class="tab-pane fade" id="tabGate">
      <div class="card"><div class="card-header">
        <span>500 lượt xe gần nhất qua cổng</span>
        <div class="d-flex gap-2">
          <input class="form-control form-control-sm" id="gateSearch" placeholder="Lọc theo biển số, ví dụ 51G" style="width:200px">
          <select class="form-select form-select-sm w-auto" id="gateDirFilter"><option value="">Vào và ra</option><option value="in">Xe vào</option><option value="out">Xe ra</option></select>
          <select class="form-select form-select-sm w-auto" id="gateStatusFilter"><option value="">Mọi kết quả</option><option value="registered">Xe đã đăng ký</option><option value="stranger">Xe lạ</option><option value="unreadable">Không đọc được</option></select>
        </div></div>
        <div class="table-wrap"><table class="table table-sm table-hover align-middle mb-0">${GATE_THEAD}<tbody id="gateHistory"></tbody></table></div>
      </div>
    </div>
  </div>`;
  if (state.historyTab === 'gate') bootstrap.Tab.getOrCreateInstance('#tabGateButton').show();
  state.historyTab = null;
  bindAreaSelect();
  if (!state.areaId) return;

  const gateEvents = await api('/api/gate/events?limit=500').catch(() => []);
  const drawGate = () => {
    const q = $('#gateSearch').value.replace(/[^0-9a-z]/gi, '').toUpperCase();
    const dir = $('#gateDirFilter').value;
    const st = $('#gateStatusFilter').value;
    const rows = gateEvents.filter((e) => (!q || (e.plate_number || '').replace(/[^0-9A-Z]/g, '').includes(q))
      && (!dir || e.direction === dir) && (!st || e.status === st));
    $('#gateHistory').innerHTML = rows.length ? rows.map((e) => gateRow(e)).join('')
      : '<tr><td colspan="10" class="empty">Không có lượt xe phù hợp</td></tr>';
  };
  ['#gateSearch', '#gateDirFilter', '#gateStatusFilter'].forEach((id) => $(id).addEventListener('input', drawGate));
  bindGateTable($('#gateHistory'));
  drawGate();

  const [events, runs] = await Promise.all([
    api(`/api/events?area_id=${state.areaId}&limit=500`),
    api(`/api/runs?area_id=${state.areaId}&limit=200`),
  ]);
  const drawEvents = () => {
    const q = $('#eventSearch').value.trim().toUpperCase();
    const type = $('#eventType').value;
    const rows = events.filter((e) => (!q || e.slot.toUpperCase().includes(q)) && (!type || e.event_type === type));
    $('#eventTable').innerHTML = rows.length ? rows.map((e) => `
      <tr><td class="ps-3">${fmtDateTime(e.time)}</td><td><b>${esc(e.slot)}</b></td>
      <td>${e.event_type === 'occupied' ? '<span class="text-busy">Ô tô vào chỗ</span>' : '<span class="text-free">Ô chuyển sang trống</span>'}</td>
      <td>${e.confidence != null ? `${Math.round(e.confidence * 100)}%` : '—'}</td><td>${e.run_id ? `#${e.run_id}` : '—'}</td></tr>`).join('')
      : '<tr><td colspan="5" class="empty">Không có sự kiện phù hợp</td></tr>';
  };
  $('#eventSearch').addEventListener('input', drawEvents);
  $('#eventType').addEventListener('change', drawEvents);
  drawEvents();

  const cameraName = (id) => state.cameras.find((c) => c.id === id)?.name ?? `#${id}`;
  $('#runTable').innerHTML = runs.length ? runs.map((r) => `
    <tr><td class="ps-3">${r.id}</td>
    <td>${r.result_image ? `<img class="thumb" src="/media/${esc(r.result_image)}" alt="Ảnh lần ${r.id}" data-title="${esc(r.source_name)} · ${fmtDateTime(r.captured_at)}" loading="lazy">` : '—'}</td>
    <td>${fmtDateTime(r.captured_at)}</td><td>${esc(cameraName(r.camera_id))}</td><td class="small">${esc(r.source_name)}</td>
    <td>${r.car_count}</td><td class="text-busy">${r.occupied_count}</td><td class="text-free">${r.free_count}</td><td>${Math.round(r.inference_ms)} ms</td></tr>`).join('')
    : '<tr><td colspan="9" class="empty">Chưa có lần nhận diện nào</td></tr>';
  $('#runTable').addEventListener('click', (e) => {
    if (e.target.matches('img.thumb')) showImage(e.target.src, e.target.dataset.title);
  });
}

// ------------------------------------------------------------------ Thống kê
async function renderStats(view) {
  await loadLookups();
  view.innerHTML = `
  <div class="page-title"><div><div class="eyebrow">Báo cáo</div><h1>Thống kê tình trạng sử dụng</h1></div>
    <div class="d-flex gap-2">${areaSelect()}
      <select class="form-select form-select-sm w-auto" id="statsRange"><option value="24">24 giờ qua</option><option value="168">7 ngày qua</option><option value="720">30 ngày qua</option></select>
    </div></div>
  <div class="row g-3 mb-3" id="statsCards"></div>
  <div class="row g-3">
    <div class="col-xl-8"><div class="card h-100"><div class="card-header">Tỷ lệ lấp đầy trung bình theo giờ</div>
      <div class="card-body"><div class="chart-box"><canvas id="hourChart"></canvas></div></div></div></div>
    <div class="col-xl-4"><div class="card h-100"><div class="card-header">Độ chính xác hệ thống nhận diện <span class="meta">tập test PUCPR+</span></div>
      <div class="card-body" id="evalBox"><div class="text-secondary small">Đang tải...</div></div></div></div>
    <div class="col-12"><div class="card"><div class="card-header">Độ chính xác nhận diện biển số <span class="meta">camera cổng · 2 mô hình YOLOv8n</span></div>
      <div class="card-body" id="plateEvalBox"><div class="text-secondary small">Đang tải...</div></div></div></div>
    <div class="col-12"><div class="card"><div class="card-header">Số xe phát hiện theo lần nhận diện <span class="meta">200 lần gần nhất</span></div>
      <div class="card-body"><div class="chart-box"><canvas id="runChart"></canvas></div></div></div></div>
  </div>`;
  bindAreaSelect();
  $('#statsRange').addEventListener('change', loadHourly);
  loadEvaluation();
  loadPlateEvaluation();
  if (!state.areaId) return;
  await loadHourly();

  const runs = (await api(`/api/runs?area_id=${state.areaId}&limit=200`)).reverse();
  chart('runChart', {
    type: 'line',
    data: {
      labels: runs.map((r) => fmtDateTime(r.captured_at)),
      datasets: [
        { label: 'Ô tô phát hiện', data: runs.map((r) => r.car_count), borderColor: '#23638f', tension: .2, pointRadius: 1.5 },
        { label: 'Ô có xe', data: runs.map((r) => r.occupied_count), borderColor: '#c2463c', tension: .2, pointRadius: 1.5 },
        { label: 'Ô trống', data: runs.map((r) => r.free_count), borderColor: '#2f8a5b', tension: .2, pointRadius: 1.5 },
      ],
    },
    options: { maintainAspectRatio: false, interaction: { mode: 'index', intersect: false }, scales: { x: { ticks: { maxTicksLimit: 10 } }, y: { beginAtZero: true } } },
  });
}

async function loadHourly() {
  const hours = $('#statsRange').value;
  const rows = await api(`/api/stats/occupancy?area_id=${state.areaId}&hours=${hours}`);
  const runs = rows.reduce((sum, r) => sum + r.runs, 0);
  const avg = rows.length ? rows.reduce((sum, r) => sum + r.occupancy_percent * r.runs, 0) / Math.max(1, runs) : 0;
  const peak = rows.reduce((best, r) => (!best || r.occupancy_percent > best.occupancy_percent ? r : best), null);
  const low = rows.reduce((best, r) => (!best || r.occupancy_percent < best.occupancy_percent ? r : best), null);
  const card = (label, value, foot) => `<div class="col-6 col-lg-3"><div class="card metric"><div class="label">${label}</div><div class="value">${value}</div><div class="foot">${foot}</div></div></div>`;
  $('#statsCards').innerHTML = card('Số lần nhận diện', runs, 'trong khoảng thời gian chọn')
    + card('Lấp đầy trung bình', `${fmtNum(avg)}%`, 'tính theo từng lần nhận diện')
    + card('Giờ cao điểm', peak ? `${fmtNum(peak.occupancy_percent)}%` : '—', peak ? `lúc ${esc(peak.hour)}` : 'chưa có dữ liệu')
    + card('Giờ vắng nhất', low ? `${fmtNum(low.occupancy_percent)}%` : '—', low ? `lúc ${esc(low.hour)}` : 'chưa có dữ liệu');
  chart('hourChart', {
    type: 'bar',
    data: {
      labels: rows.map((r) => r.hour.slice(5)),
      datasets: [{ label: 'Tỷ lệ lấp đầy (%)', data: rows.map((r) => r.occupancy_percent), backgroundColor: '#23638f', borderRadius: 3 }],
    },
    options: { maintainAspectRatio: false, scales: { y: { min: 0, max: 100, ticks: { callback: (v) => `${v}%` } } }, plugins: { legend: { display: false } } },
  });
}

async function loadEvaluation() {
  const box = $('#evalBox');
  try {
    const { summary: s } = await api('/api/evaluation');
    const pct = (v) => `${fmtNum(v * 100, 2)}%`;
    box.innerHTML = `
      <table class="table table-sm mb-2"><tbody>
        <tr><td>Accuracy trạng thái ô</td><td class="text-end fw-semibold">${pct(s.slot_accuracy)}</td></tr>
        <tr><td>Precision (có xe)</td><td class="text-end">${pct(s.slot_precision)}</td></tr>
        <tr><td>Recall (có xe)</td><td class="text-end">${pct(s.slot_recall)}</td></tr>
        <tr><td>F1-score</td><td class="text-end">${fmtNum(s.slot_f1, 4)}</td></tr>
        <tr><td>Sai số đếm xe (MAE / RMSE)</td><td class="text-end">${fmtNum(s.car_count_MAE, 2)} / ${fmtNum(s.car_count_RMSE, 2)}</td></tr>
        <tr><td>Suy luận trung bình (CPU)</td><td class="text-end">${fmtNum(s.avg_inference_ms_cpu, 0)} ms</td></tr>
      </tbody></table>
      <div class="small text-secondary">${s.images} ảnh × ${s.slots_per_image} ô, ngưỡng tin cậy ${fmtNum(s.conf_threshold, 2)}. Chạy lại: <code>python tools/evaluate_slots.py</code></div>`;
  } catch (e) {
    box.innerHTML = `<div class="text-secondary small">${esc(e.message)}</div>`;
  }
}

async function loadPlateEvaluation() {
  const box = $('#plateEvalBox');
  try {
    const r = await api('/api/evaluation/plates');
    const pct = (v) => (v != null ? `${fmtNum(v * 100, 1)}%` : '—');
    const d = r.plate_detector, c = r.char_detector, crop = r.plate_reading_on_crops, car = r.end_to_end.car, moto = r.end_to_end.motorbike;
    box.innerHTML = `<div class="row g-3">
      <div class="col-lg-4"><div class="small fw-semibold mb-1">1. Tìm vùng biển số</div><table class="table table-sm mb-0"><tbody>
        <tr><td>Precision / Recall</td><td class="text-end">${pct(d.precision)} / ${pct(d.recall)}</td></tr>
        <tr><td>mAP50 / mAP50-95</td><td class="text-end">${pct(d.mAP50)} / ${pct(d.mAP50_95)}</td></tr></tbody></table>
        <div class="small text-secondary mt-1">${esc(d.dataset)}</div></div>
      <div class="col-lg-4"><div class="small fw-semibold mb-1">2. Đọc ký tự</div><table class="table table-sm mb-0"><tbody>
        <tr><td>mAP50 / mAP50-95 (30 lớp)</td><td class="text-end">${pct(c.mAP50)} / ${pct(c.mAP50_95)}</td></tr>
        <tr><td>Đúng cả chuỗi (${crop.images} biển đã cắt)</td><td class="text-end fw-semibold">${pct(crop.exact_match)}</td></tr>
        <tr><td>Đúng theo ký tự</td><td class="text-end">${pct(crop.char_accuracy)}</td></tr></tbody></table></div>
      <div class="col-lg-4"><div class="small fw-semibold mb-1">3. Toàn luồng: ảnh cổng → biển số</div><table class="table table-sm mb-0"><tbody>
        <tr><td>Ô tô (${car.images} ảnh): đúng cả chuỗi</td><td class="text-end fw-semibold">${pct(car.exact_match)}</td></tr>
        <tr><td>Xe máy (${moto.images} ảnh): đúng cả chuỗi</td><td class="text-end">${pct(moto.exact_match)}</td></tr>
        <tr><td>Thời gian trung bình (CPU)</td><td class="text-end">${fmtNum(r.end_to_end.avg_ms_cpu, 0)} ms</td></tr></tbody></table></div>
    </div><div class="small text-secondary mt-2">Ảnh đánh giá không dùng khi huấn luyện. Chạy lại: <code>python tools/evaluate_plates.py</code></div>`;
  } catch (e) {
    box.innerHTML = `<div class="text-secondary small">${esc(e.message)}</div>`;
  }
}

// ------------------------------------------------------------------ Cảnh báo
async function renderAlerts(view) {
  const alerts = await api('/api/alerts?open_only=false&limit=200');
  const names = Object.fromEntries((await api('/api/areas')).map((a) => [a.id, a.name]));
  view.innerHTML = `
  <div class="page-title"><div><div class="eyebrow">Giám sát</div><h1>Cảnh báo</h1></div>
    <span class="small text-secondary">Cảnh báo tự mở khi bãi vượt ngưỡng gần đầy/đầy hoặc camera lỗi, và tự đóng khi trở lại bình thường.</span></div>
  <div class="card"><div class="table-wrap"><table class="table table-sm table-hover mb-0">
    <thead><tr><th class="ps-3">Thời điểm</th><th>Mức</th><th>Khu vực</th><th>Nội dung</th><th>Lấp đầy</th><th>Trạng thái</th></tr></thead>
    <tbody>${alerts.length ? alerts.map((a) => `
      <tr><td class="ps-3">${fmtDateTime(a.created_at)}</td><td>${statusBadge(a.level)}</td><td>${esc(names[a.area_id] ?? a.area_id)}</td>
      <td>${esc(a.message)}</td><td>${a.occupancy_percent != null ? `${fmtNum(a.occupancy_percent)}%` : '—'}</td>
      <td>${a.resolved_at ? `<span class="text-secondary small">Đã đóng ${fmtDateTime(a.resolved_at)}</span>` : '<span class="badge text-bg-danger">Đang mở</span>'}</td></tr>`).join('')
      : '<tr><td colspan="6" class="empty">Chưa có cảnh báo</td></tr>'}</tbody>
  </table></div></div>`;
  updateAlertBadge(alerts.filter((a) => !a.resolved_at).length);
}

// ------------------------------------------------------------------ Trang quản lý (CRUD dùng chung)
const OWNER_TYPES = { lecturer: 'Giảng viên', staff: 'Cán bộ, nhân viên', student: 'Sinh viên', guest: 'Khách' };
const SOURCE_TYPES = { image: 'Ảnh / thư mục ảnh (mô phỏng)', video: 'File video', rtsp: 'Luồng RTSP', webcam: 'Webcam' };
const areaName = (id) => esc(state.areas.find((a) => a.id === id)?.name ?? '—');
const cameraName = (id) => esc(state.cameras.find((c) => c.id === id)?.name ?? '—');

const RESOURCES = {
  areas: {
    title: 'Khu vực bãi đỗ', endpoint: '/api/areas', noun: 'khu vực',
    columns: [['code', 'Mã'], ['name', 'Tên khu vực'], ['near_full_percent', 'Ngưỡng gần đầy', (v) => `${v}%`],
      ['id', 'Số vị trí', (v) => state.slotCount?.[v] ?? '—'], ['description', 'Mô tả', esc]],
    fields: [
      { name: 'code', label: 'Mã khu vực', required: true },
      { name: 'name', label: 'Tên khu vực', required: true },
      { name: 'near_full_percent', label: 'Ngưỡng cảnh báo gần đầy (%)', type: 'number', min: 1, max: 100, default: 80 },
      { name: 'description', label: 'Mô tả', type: 'textarea' },
    ],
  },
  cameras: {
    title: 'Camera giám sát', endpoint: '/api/cameras', noun: 'camera',
    columns: [['name', 'Tên'], ['area_id', 'Khu vực', areaName], ['source_type', 'Loại nguồn', (v) => esc(SOURCE_TYPES[v] ?? v)],
      ['source_url', 'Nguồn', (v) => `<code class="poly">${esc(v)}</code>`], ['status', 'Trạng thái', statusBadge],
      ['frame_width', 'Khung hình', (v, r) => (v ? `${v}×${r.frame_height}` : '—')], ['last_frame_at', 'Khung hình gần nhất', fmtDateTime]],
    fields: [
      { name: 'area_id', label: 'Khu vực', type: 'select', options: () => state.areas.map((a) => [a.id, a.name]), required: true, number: true },
      { name: 'name', label: 'Tên camera', required: true },
      { name: 'source_type', label: 'Loại nguồn', type: 'select', options: () => Object.entries(SOURCE_TYPES), default: 'image' },
      { name: 'source_url', label: 'Nguồn', help: 'Ảnh/thư mục/video: đường dẫn (tương đối với thư mục đồ án). RTSP: rtsp://... Webcam: số thứ tự, ví dụ 0.' },
      { name: 'status', label: 'Trạng thái', type: 'select', options: () => [['active', 'Hoạt động'], ['inactive', 'Tắt'], ['error', 'Lỗi']], default: 'active' },
    ],
    actions: (row) => `<button class="btn btn-sm btn-outline-primary" data-detect="${row.id}" title="Nhận diện 1 khung hình"><i class="bi bi-cpu"></i></button>`,
  },
  slots: {
    title: 'Vị trí đỗ', endpoint: '/api/slots', noun: 'vị trí đỗ',
    columns: [['code', 'Mã'], ['area_id', 'Khu vực', areaName], ['camera_id', 'Camera', cameraName], ['current_status', 'Trạng thái', statusBadge],
      ['status_updated_at', 'Cập nhật', fmtDateTime], ['is_active', 'Sử dụng', (v) => (v ? 'Có' : '<span class="text-secondary">Ngừng</span>')],
      ['polygon', 'Vùng (toạ độ 0..1)', (v) => `<code class="poly">${v.length} điểm · (${v[0].map((x) => x.toFixed(3)).join(', ')})…</code>`]],
    fields: [
      { name: 'area_id', label: 'Khu vực', type: 'select', options: () => state.areas.map((a) => [a.id, a.name]), required: true, number: true },
      { name: 'camera_id', label: 'Camera', type: 'select', options: () => [['', '— Không gắn camera —'], ...state.cameras.map((c) => [c.id, c.name])], number: true },
      { name: 'code', label: 'Mã vị trí', required: true },
      { name: 'polygon', label: 'Vùng ô đỗ (JSON)', type: 'json', required: true, default: [[0.1, 0.1], [0.2, 0.1], [0.2, 0.2], [0.1, 0.2]],
        help: 'Danh sách đỉnh [x, y] theo tỷ lệ khung hình (0..1), tối thiểu 3 đỉnh.' },
      { name: 'is_active', label: 'Đang sử dụng', type: 'checkbox', default: true },
    ],
  },
  vehicles: {
    title: 'Thông tin ô tô', endpoint: '/api/vehicles', noun: 'ô tô',
    columns: [['plate_number', 'Biển số'], ['owner_name', 'Chủ xe'], ['owner_type', 'Đối tượng', (v) => esc(OWNER_TYPES[v] ?? v)],
      ['phone', 'Điện thoại'], ['brand', 'Hãng xe'], ['color', 'Màu'], ['note', 'Ghi chú', esc]],
    fields: [
      { name: 'plate_number', label: 'Biển số', required: true, placeholder: '29A-123.45' },
      { name: 'owner_name', label: 'Chủ xe', required: true },
      { name: 'owner_type', label: 'Đối tượng', type: 'select', options: () => Object.entries(OWNER_TYPES), default: 'staff' },
      { name: 'phone', label: 'Điện thoại' },
      { name: 'brand', label: 'Hãng xe' },
      { name: 'color', label: 'Màu' },
      { name: 'note', label: 'Ghi chú', type: 'textarea' },
    ],
  },
  rates: {
    title: 'Bảng giá', endpoint: '/api/fees/rates', noun: 'bảng giá', adminOnly: true,
    columns: [],
    fields: [
      { name: 'is_free', label: 'Miễn phí cho đối tượng này', type: 'checkbox', default: false },
      { name: 'base_hours', label: 'Số giờ của lượt đầu', type: 'number', min: 0, max: 72, default: 4 },
      { name: 'base_fee', label: 'Giá lượt đầu (đồng)', type: 'number', min: 0, default: 0 },
      { name: 'extra_hour_fee', label: 'Mỗi giờ tiếp theo (đồng)', type: 'number', min: 0, default: 0 },
      { name: 'daily_cap', label: 'Tối đa mỗi 24 giờ (đồng, 0 = không giới hạn)', type: 'number', min: 0, default: 0 },
      { name: 'grace_minutes', label: 'Miễn phí nếu ra trong (phút)', type: 'number', min: 0, max: 240, default: 10 },
    ],
  },
  users: {
    title: 'Tài khoản', endpoint: '/api/users', noun: 'tài khoản', adminOnly: true,
    columns: [['username', 'Tên đăng nhập'], ['full_name', 'Họ tên'], ['role', 'Vai trò', statusBadge],
      ['is_active', 'Trạng thái', (v) => (v ? 'Hoạt động' : '<span class="text-danger">Đã khoá</span>')],
      ['last_login_at', 'Đăng nhập gần nhất', fmtDateTime], ['created_at', 'Ngày tạo', fmtDateTime]],
    fields: [
      { name: 'username', label: 'Tên đăng nhập', required: true },
      { name: 'full_name', label: 'Họ tên', required: true },
      { name: 'role', label: 'Vai trò', type: 'select', options: () => [['staff', 'Nhân viên bãi xe (chỉ xem)'], ['admin', 'Quản trị viên']], default: 'staff' },
      { name: 'is_active', label: 'Cho phép đăng nhập', type: 'checkbox', default: true },
      { name: 'password', label: 'Mật khẩu', type: 'password', help: 'Ít nhất 8 ký tự. Khi sửa: để trống nếu không đổi.' },
    ],
  },
};

async function renderCrud(view, key) {
  const res = RESOURCES[key];
  if (res.adminOnly && !isAdmin()) {
    view.innerHTML = '<div class="empty">Chức năng này chỉ dành cho quản trị viên.</div>';
    return;
  }
  await loadLookups();
  const rows = await api(res.endpoint);
  if (key === 'areas') {
    const slots = await api('/api/slots');
    state.slotCount = slots.reduce((m, s) => ({ ...m, [s.area_id]: (m[s.area_id] || 0) + 1 }), {});
  }
  const canEdit = isAdmin();
  view.innerHTML = `
  <div class="page-title"><div><div class="eyebrow">Quản lý</div><h1>${res.title}</h1></div>
    <div class="d-flex gap-2">
      <input class="form-control form-control-sm" id="crudSearch" placeholder="Tìm kiếm..." style="width:220px">
      ${canEdit ? `<button class="btn btn-sm btn-primary" id="crudAdd"><i class="bi bi-plus-lg me-1"></i>Thêm ${res.noun}</button>` : ''}
    </div></div>
  <div class="card"><div class="card-header"><span id="crudCount"></span>${canEdit ? '' : '<span class="meta">Tài khoản nhân viên chỉ được xem</span>'}</div>
    <div class="table-wrap"><table class="table table-sm table-hover align-middle mb-0">
      <thead><tr>${res.columns.map(([, label]) => `<th>${label}</th>`).join('')}<th class="text-end pe-3">Thao tác</th></tr></thead>
      <tbody id="crudRows"></tbody></table></div></div>`;

  const draw = () => {
    const q = $('#crudSearch').value.trim().toLowerCase();
    const shown = rows.filter((r) => !q || res.columns.some(([field]) => String(r[field] ?? '').toLowerCase().includes(q)));
    $('#crudCount').textContent = `${shown.length} / ${rows.length} ${res.noun}`;
    $('#crudRows').innerHTML = shown.length ? shown.map((r) => `<tr>
      ${res.columns.map(([field, , format]) => `<td>${format ? format(r[field], r) : esc(r[field] ?? '—')}</td>`).join('')}
      <td class="text-end pe-3 text-nowrap">
        ${res.actions ? res.actions(r) : ''}
        ${canEdit ? `<button class="btn btn-sm btn-outline-secondary" data-edit="${r.id}" title="Sửa"><i class="bi bi-pencil"></i></button>
        <button class="btn btn-sm btn-outline-danger" data-delete="${r.id}" title="Xoá"><i class="bi bi-trash"></i></button>` : ''}
      </td></tr>`).join('') : `<tr><td colspan="${res.columns.length + 1}" class="empty">Không có dữ liệu</td></tr>`;
  };
  draw();
  $('#crudSearch').addEventListener('input', draw);
  $('#crudAdd')?.addEventListener('click', () => openForm(key, null));
  $('#crudRows').addEventListener('click', async (e) => {
    const button = e.target.closest('button');
    if (!button) return;
    if (button.dataset.edit) openForm(key, rows.find((r) => r.id === Number(button.dataset.edit)));
    if (button.dataset.delete) {
      const row = rows.find((r) => r.id === Number(button.dataset.delete));
      const label = row.name || row.code || row.plate_number || row.username;
      if (!confirm(`Xoá ${res.noun} "${label}"? Dữ liệu liên quan (lịch sử, vị trí đỗ...) cũng có thể bị xoá theo.`)) return;
      try {
        await api(`${res.endpoint}/${row.id}`, { method: 'DELETE' });
        toast(`Đã xoá ${res.noun} ${label}`);
        route();
      } catch (err) { toast(err.message, 'danger'); }
    }
    if (button.dataset.detect) {
      button.disabled = true;
      try {
        const run = await api(`/api/cameras/${button.dataset.detect}/detect`, { method: 'POST' });
        toast(`Đã nhận diện: ${run.car_count} ô tô, ${run.occupied_count} ô có xe`);
        route();
      } catch (err) { toast(err.message, 'danger'); button.disabled = false; }
    }
  });
}

let formContext = null;

function openForm(key, row, prefill = {}) {
  const res = RESOURCES[key];
  formContext = { key, row };
  $('#formTitle').textContent = `${row ? 'Sửa' : 'Thêm'} ${res.noun}${row?.category_text ? `: ${row.category_text}` : ''}`;
  $('#formError').textContent = '';
  $('#formBody').innerHTML = res.fields.map((f) => {
    let value = row ? row[f.name] : (prefill[f.name] ?? f.default);
    if (f.type === 'password') value = '';
    const id = `f_${f.name}`;
    const help = f.help ? `<div class="form-text">${esc(f.help)}</div>` : '';
    const req = f.required ? 'required' : '';
    if (f.type === 'checkbox') {
      return `<div class="form-check mb-3"><input class="form-check-input" type="checkbox" id="${id}" ${value ? 'checked' : ''}>
        <label class="form-check-label" for="${id}">${f.label}</label>${help}</div>`;
    }
    let input;
    if (f.type === 'select') {
      input = `<select class="form-select" id="${id}" ${req}>${f.options().map(([v, label]) => `<option value="${esc(v)}" ${String(v) === String(value ?? '') ? 'selected' : ''}>${esc(label)}</option>`).join('')}</select>`;
    } else if (f.type === 'textarea' || f.type === 'json') {
      const text = f.type === 'json' ? JSON.stringify(value ?? null) : (value ?? '');
      input = `<textarea class="form-control ${f.type === 'json' ? 'font-monospace small' : ''}" id="${id}" rows="${f.type === 'json' ? 4 : 3}" ${req}>${esc(text)}</textarea>`;
    } else {
      const type = f.type === 'number' ? 'number' : f.type === 'password' ? 'password' : 'text';
      input = `<input class="form-control" id="${id}" type="${type}" value="${esc(value ?? '')}" ${f.min != null ? `min="${f.min}"` : ''} ${f.max != null ? `max="${f.max}"` : ''}
        ${f.placeholder ? `placeholder="${esc(f.placeholder)}"` : ''} ${type === 'password' ? 'autocomplete="new-password"' : ''} ${req}>`;
    }
    return `<div class="mb-3"><label class="form-label" for="${id}">${f.label}${f.required ? ' <span class="text-danger">*</span>' : ''}</label>${input}${help}</div>`;
  }).join('');
  bootstrap.Modal.getOrCreateInstance('#formModal').show();
}

async function submitForm(event) {
  event.preventDefault();
  const { key, row } = formContext;
  const res = RESOURCES[key];
  const body = {};
  try {
    for (const f of res.fields) {
      const el = document.getElementById(`f_${f.name}`);
      let value;
      if (f.type === 'checkbox') value = el.checked;
      else if (f.type === 'json') {
        try { value = JSON.parse(el.value); } catch { throw new Error(`${f.label}: JSON không hợp lệ`); }
      } else if (f.type === 'number' || f.number) value = el.value === '' ? null : Number(el.value);
      else value = el.value.trim() === '' ? null : el.value.trim();
      if (f.required && (value === null || value === '')) throw new Error(`Vui lòng nhập ${f.label.toLowerCase()}`);
      if (value !== null || f.type !== 'number') body[f.name] = value;
    }
    await api(row ? `${res.endpoint}/${row.id}` : res.endpoint, { method: row ? 'PUT' : 'POST', body });
    bootstrap.Modal.getOrCreateInstance('#formModal').hide();
    toast(`Đã lưu ${res.noun}`);
    route();
  } catch (e) {
    $('#formError').textContent = e.message;
  }
}

// ------------------------------------------------------------------ điều hướng
const PAGES = {
  dashboard: ['Tổng quan', renderDashboard],
  gate: ['Cổng vào/ra', renderGate],
  fees: ['Thu phí', renderFees],
  guide: ['Bảng chỉ dẫn', renderGuide],
  history: ['Lịch sử', renderHistory],
  stats: ['Thống kê', renderStats],
  alerts: ['Cảnh báo', renderAlerts],
  areas: ['Khu vực bãi đỗ', (v) => renderCrud(v, 'areas')],
  slots: ['Vị trí đỗ', (v) => renderCrud(v, 'slots')],
  cameras: ['Camera', (v) => renderCrud(v, 'cameras')],
  vehicles: ['Ô tô', (v) => renderCrud(v, 'vehicles')],
  users: ['Tài khoản', (v) => renderCrud(v, 'users')],
};

async function route() {
  clearInterval(state.timer);
  Object.values(state.charts).forEach((c) => c.destroy());
  state.charts = {};
  const key = PAGES[location.hash.slice(1)] ? location.hash.slice(1) : 'dashboard';
  const [title, render] = PAGES[key];
  document.title = `${title} | TLU Smart Parking`;
  $('#crumb').textContent = `TLU Smart Parking / ${title}`;
  document.querySelectorAll('.sidebar .nav-link').forEach((a) => a.classList.toggle('active', a.getAttribute('href') === `#${key}`));
  $('#sidebar').classList.remove('open');
  const view = $('#view');
  view.innerHTML = '<div class="empty"><span class="spinner-border spinner-border-sm me-2"></span>Đang tải...</div>';
  try {
    await render(view);
  } catch (e) {
    view.innerHTML = `<div class="alert alert-danger">Không tải được trang: ${esc(e.message)}</div>`;
  }
}

async function init() {
  state.user = await api('/api/auth/me');
  $('#userName').textContent = state.user.full_name;
  $('#userRole').textContent = `${state.user.username} · ${state.user.role === 'admin' ? 'Quản trị viên' : 'Nhân viên bãi xe'}`;
  document.querySelectorAll('.admin-only').forEach((el) => el.classList.toggle('d-none', !isAdmin()));

  $('#logoutButton').addEventListener('click', async () => {
    await api('/api/auth/logout', { method: 'POST' }).catch(() => {});
    location.href = '/login';
  });
  $('#changePasswordButton').addEventListener('click', () => {
    $('#passwordForm').reset();
    $('#passwordError').textContent = '';
    bootstrap.Modal.getOrCreateInstance('#passwordModal').show();
  });
  $('#passwordForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await api('/api/auth/password', { method: 'POST', body: { current_password: $('#currentPassword').value, new_password: $('#newPassword').value } });
      bootstrap.Modal.getOrCreateInstance('#passwordModal').hide();
      toast('Đã đổi mật khẩu');
    } catch (err) { $('#passwordError').textContent = err.message; }
  });
  $('#crudForm').addEventListener('submit', submitForm);
  $('#menuToggle').addEventListener('click', () => $('#sidebar').classList.toggle('open'));
  const tick = () => { $('#clock').textContent = new Date().toLocaleString('vi-VN', { dateStyle: 'medium', timeStyle: 'medium' }); };
  tick();
  setInterval(tick, 1000);
  api('/api/alerts?open_only=true').then((a) => updateAlertBadge(a.length)).catch(() => {});

  window.addEventListener('hashchange', route);
  route();
}

init();
