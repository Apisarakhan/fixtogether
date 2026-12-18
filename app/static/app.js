// ============================================================
// ตัวแปรสถานะหลักของหน้าเว็บ (State)
// ============================================================
let currentUser = null;        // เก็บข้อมูลผู้ใช้ที่ Login อยู่
let technicians = [];          // รายชื่อทีมช่าง (เอาไว้ใส่ dropdown)
let allReportsCache = [];      // เก็บรายการเคสล่าสุดไว้เปิดดูรายละเอียด
let selectedBeforeSample = ""; // URL รูปตัวอย่างก่อนซ่อม (กรณีไม่ได้อัปโหลดไฟล์)
let selectedAfterSample = "";  // URL รูปตัวอย่างหลังซ่อม

// เริ่มทำงานเมื่อโหลดหน้าเว็บเสร็จ
document.addEventListener("DOMContentLoaded", async () => {
  await loadTechnicians();
  const savedUser = localStorage.getItem("fixtogether_user");
  if (savedUser) {
    startSession(JSON.parse(savedUser));
  }
});

// ============================================================
// 1. ระบบเข้าสู่ระบบ / สมัครสมาชิก (Authentication)
// ============================================================
function switchAuthTab(tab) {
  const isLogin = tab === "login";
  document.getElementById("login-form").classList.toggle("hidden", !isLogin);
  document.getElementById("register-form").classList.toggle("hidden", isLogin);

  document.getElementById("tab-login").className = isLogin
    ? "py-2 rounded-lg bg-white text-blue-600 shadow-xs"
    : "py-2 rounded-lg text-slate-500";
  document.getElementById("tab-register").className = !isLogin
    ? "py-2 rounded-lg bg-white text-emerald-600 shadow-xs"
    : "py-2 rounded-lg text-slate-500";
}

async function handleLogin(event) {
  event.preventDefault();
  const username = document.getElementById("login-username").value;
  const password = document.getElementById("login-password").value;
  await loginRequest(username, password);
}

async function quickLogin(username) {
  await loginRequest(username, "1234");
}

async function loginRequest(username, password) {
  const res = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "เข้าสู่ระบบไม่สำเร็จ");
    return;
  }
  startSession(data.user);
}

async function handleRegister(event) {
  event.preventDefault();
  const full_name = document.getElementById("reg-fullname").value;
  const username = document.getElementById("reg-username").value;
  const password = document.getElementById("reg-password").value;

  const res = await fetch("/api/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ full_name, username, password }),
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "สมัครสมาชิกไม่สำเร็จ");
    return;
  }
  alert("สมัครสมาชิกสำเร็จ!");
  startSession(data.user);
}

function startSession(user) {
  currentUser = user;
  localStorage.setItem("fixtogether_user", JSON.stringify(user));

  // ซ่อนหน้า Login และแสดงหน้าแอปตาม Role
  document.getElementById("auth-section").classList.add("hidden");
  document.getElementById("app-section").classList.remove("hidden");
  document.getElementById("nav-user").classList.remove("hidden");

  const roleLabels = { citizen: "ประชาชน", authority: "เจ้าหน้าที่เขต", technician: "ทีมช่างซ่อมบำรุง" };
  document.getElementById("nav-user-name").innerText = user.full_name;
  document.getElementById("nav-user-role").innerText = roleLabels[user.role] || user.role;

  // เปิดเฉพาะ View ที่ตรงกับบทบาทของผู้ใช้
  document.getElementById("view-citizen").classList.toggle("hidden", user.role !== "citizen");
  document.getElementById("view-authority").classList.toggle("hidden", user.role !== "authority");
  document.getElementById("view-technician").classList.toggle("hidden", user.role !== "technician");

  if (user.role === "citizen") loadCitizenReports();
  if (user.role === "authority") {
    loadStats();
    loadAuthorityReports();
  }
  if (user.role === "technician") loadTechnicianReports();
}

function logout() {
  currentUser = null;
  localStorage.removeItem("fixtogether_user");
  document.getElementById("auth-section").classList.remove("hidden");
  document.getElementById("app-section").classList.add("hidden");
  document.getElementById("nav-user").classList.add("hidden");
}

// ============================================================
// 2. ฟังก์ชันช่วยแสดงผล (Helpers)
// ============================================================
function statusBadge(status) {
  const styles = {
    "รอตรวจสอบ": "bg-amber-100 text-amber-800",
    "กำลังซ่อม": "bg-blue-100 text-blue-800",
    "รอตรวจรับ": "bg-purple-100 text-purple-800",
    "เสร็จสิ้น": "bg-emerald-100 text-emerald-800",
    "ปฏิเสธ": "bg-rose-100 text-rose-800",
  };
  const cls = styles[status] || "bg-slate-100 text-slate-700";
  return `<span class="px-2.5 py-0.5 rounded-full text-xs font-medium ${cls}">${status}</span>`;
}

function openModal(id) {
  document.getElementById(id).classList.remove("hidden");
}

function closeModal(id) {
  document.getElementById(id).classList.add("hidden");
}

async function loadTechnicians() {
  const res = await fetch("/api/technicians");
  if (res.ok) technicians = await res.json();
}

// ============================================================
// 3. หน้าประชาชน (Citizen): แจ้งซ่อม / ดูประวัติ / ยกเลิก / รีวิว
// ============================================================
function previewReportImage(event) {
  const file = event.target.files[0];
  if (!file) return;
  selectedBeforeSample = "";
  const img = document.getElementById("rep-preview");
  img.src = URL.createObjectURL(file);
  img.classList.remove("hidden");
}

function pickSampleBefore(url, defaultDesc) {
  selectedBeforeSample = url;
  document.getElementById("rep-image").value = "";
  const img = document.getElementById("rep-preview");
  img.src = url;
  img.classList.remove("hidden");
  if (!document.getElementById("rep-description").value) {
    document.getElementById("rep-description").value = defaultDesc;
  }
}

async function submitReport(event) {
  event.preventDefault();
  const formData = new FormData();
  formData.append("reporter_id", currentUser.id);
  formData.append("location", document.getElementById("rep-location").value);
  formData.append("description", document.getElementById("rep-description").value);

  const fileInput = document.getElementById("rep-image");
  if (fileInput.files.length > 0) {
    formData.append("image", fileInput.files[0]);
  } else if (selectedBeforeSample) {
    formData.append("sample_image", selectedBeforeSample);
  }

  const res = await fetch("/api/reports", { method: "POST", body: formData });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "แจ้งซ่อมไม่สำเร็จ");
    return;
  }

  alert(`แจ้งซ่อมสำเร็จ! (เคส #${data.id})\nประเมินเบื้องต้น: ${data.damage_type} | งบประมาณ ~${data.estimated_budget.toLocaleString()} บาท`);
  document.getElementById("report-form").reset();
  document.getElementById("rep-preview").classList.add("hidden");
  selectedBeforeSample = "";
  loadCitizenReports();
}

async function loadCitizenReports() {
  const res = await fetch(`/api/reports?reporter_id=${currentUser.id}`);
  const reports = await res.json();
  allReportsCache = reports;

  const container = document.getElementById("citizen-list");
  if (reports.length === 0) {
    container.innerHTML = `<p class="text-center text-sm text-slate-400 py-8">ยังไม่มีรายการแจ้งซ่อม</p>`;
    return;
  }

  container.innerHTML = reports.map((r) => `
    <div class="p-4 border border-slate-200 rounded-xl flex flex-col sm:flex-row gap-3">
      <img src="${r.before_image}" class="w-full sm:w-28 h-24 object-cover rounded-lg border" alt="ถนนชำรุด" />
      <div class="flex-grow space-y-1 text-xs">
        <div class="flex items-center justify-between gap-2">
          <span class="font-bold text-slate-900">เคส #${r.id} • ${r.location}</span>
          ${statusBadge(r.status)}
        </div>
        <p class="text-slate-600">${r.description}</p>
        <div class="text-slate-500">
          ประเภท: <b>${r.damage_type}</b> | ระดับ: <b>${r.severity}</b> | งบประเมิน: <b>฿${r.estimated_budget.toLocaleString()}</b>
        </div>
        <div class="flex flex-wrap items-center gap-2 pt-1.5">
          <button onclick="openDetailModal(${r.id})" class="px-2.5 py-1 bg-slate-100 hover:bg-slate-200 rounded-lg">
            ดูรายละเอียด
          </button>
          ${r.status === "รอตรวจสอบ" ? `
            <button onclick="deleteReport(${r.id})" class="px-2.5 py-1 bg-rose-50 hover:bg-rose-100 text-rose-600 rounded-lg">
              ยกเลิกเคส
            </button>
          ` : ""}
          ${r.status === "เสร็จสิ้น" && !r.rating ? `
            <button onclick="openFeedbackModal(${r.id})" class="px-2.5 py-1 bg-amber-500 hover:bg-amber-600 text-white rounded-lg font-medium">
              ★ ให้คะแนนความพึงพอใจ
            </button>
          ` : ""}
          ${r.rating ? `<span class="text-amber-500 font-semibold">${"★".repeat(r.rating)} (${r.rating}/5)</span>` : ""}
        </div>
      </div>
    </div>
  `).join("");
}

async function deleteReport(id) {
  if (!confirm(`ต้องการยกเลิกเคส #${id} ใช่หรือไม่?`)) return;
  const res = await fetch(`/api/reports/${id}`, { method: "DELETE" });
  if (res.ok) loadCitizenReports();
}

// ============================================================
// 4. หน้าเจ้าหน้าที่ (Authority): สถิติ / มอบหมายช่าง / ตรวจรับงาน
// ============================================================
async function loadStats() {
  const res = await fetch("/api/stats");
  const s = await res.json();
  document.getElementById("stat-total").innerText = s.total;
  document.getElementById("stat-pending").innerText = s.pending;
  document.getElementById("stat-progress").innerText = s.in_progress;
  document.getElementById("stat-completed").innerText = s.completed;
}

async function loadAuthorityReports() {
  const status = document.getElementById("authority-filter").value;
  const url = status ? `/api/reports?status=${encodeURIComponent(status)}` : "/api/reports";
  const res = await fetch(url);
  const reports = await res.json();
  allReportsCache = reports;

  const techOptions = technicians.map((t) => `<option value="${t.id}">${t.full_name}</option>`).join("");
  const tbody = document.getElementById("authority-tbody");

  if (reports.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-center py-6 text-slate-400">ไม่พบรายการเคส</td></tr>`;
    return;
  }

  tbody.innerHTML = reports.map((r) => `
    <tr class="hover:bg-slate-50">
      <td class="py-3 px-3 font-bold text-slate-900 whitespace-nowrap">#${r.id}</td>
      <td class="py-3 px-3">
        <div class="flex items-center gap-2.5">
          <img src="${r.before_image}" class="w-11 h-11 object-cover rounded-lg border shrink-0" />
          <div>
            <div class="font-semibold text-slate-800">${r.location}</div>
            <div class="text-slate-500 line-clamp-1">${r.description}</div>
          </div>
        </div>
      </td>
      <td class="py-3 px-3 whitespace-nowrap">
        <div>${r.damage_type}</div>
        <div class="text-slate-500">ระดับ ${r.severity} • ฿${r.estimated_budget.toLocaleString()}</div>
      </td>
      <td class="py-3 px-3 whitespace-nowrap">${statusBadge(r.status)}</td>
      <td class="py-3 px-3 whitespace-nowrap text-slate-600">${r.technician_name || "-"}</td>
      <td class="py-3 px-3 whitespace-nowrap">
        <div class="flex items-center gap-1.5">
          <button onclick="openDetailModal(${r.id})" class="px-2.5 py-1 bg-slate-100 hover:bg-slate-200 rounded-lg">
            รายละเอียด
          </button>
          ${r.status === "รอตรวจสอบ" ? `
            <select id="tech-select-${r.id}" class="px-2 py-1 border border-slate-300 rounded-lg bg-white">
              ${techOptions}
            </select>
            <button onclick="assignCase(${r.id})" class="px-2.5 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded-lg">
              มอบหมาย
            </button>
            <button onclick="rejectCase(${r.id})" class="px-2.5 py-1 bg-rose-50 hover:bg-rose-100 text-rose-600 rounded-lg">
              ปฏิเสธ
            </button>
          ` : ""}
          ${r.status === "รอตรวจรับ" ? `
            <button onclick="openDetailModal(${r.id})" class="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg">
              ตรวจรับงาน
            </button>
          ` : ""}
        </div>
      </td>
    </tr>
  `).join("");
}

async function assignCase(id) {
  const techId = Number(document.getElementById(`tech-select-${id}`).value);
  await fetch(`/api/reports/${id}/assign`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ technician_id: techId }),
  });
  loadStats();
  loadAuthorityReports();
}

async function rejectCase(id) {
  if (!confirm(`ยืนยันการปฏิเสธเคส #${id}?`)) return;
  await fetch(`/api/reports/${id}/reject`, { method: "POST" });
  loadStats();
  loadAuthorityReports();
}

async function reviewCase(id, decision) {
  await fetch(`/api/reports/${id}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision }),
  });
  closeModal("modal-detail");
  loadStats();
  loadAuthorityReports();
}

// ============================================================
// 5. หน้าทีมช่าง (Technician): ดูใบงาน / ส่งรูปหลังซ่อม
// ============================================================
async function loadTechnicianReports() {
  const res = await fetch(`/api/reports?technician_id=${currentUser.id}`);
  const reports = await res.json();
  allReportsCache = reports;

  const container = document.getElementById("technician-list");
  if (reports.length === 0) {
    container.innerHTML = `<div class="col-span-3 text-center py-10 bg-white rounded-xl border text-sm text-slate-400">ยังไม่มีใบงานที่ได้รับมอบหมาย</div>`;
    return;
  }

  container.innerHTML = reports.map((r) => `
    <div class="bg-white p-4 rounded-2xl border border-slate-200 flex flex-col justify-between gap-3">
      <div class="space-y-2 text-xs">
        <div class="flex justify-between items-center">
          <span class="font-bold text-slate-900">เคส #${r.id}</span>
          ${statusBadge(r.status)}
        </div>
        <img src="${r.before_image}" class="w-full h-36 object-cover rounded-xl border" />
        <div class="font-semibold text-slate-800 text-sm">${r.location}</div>
        <p class="text-slate-600">${r.description}</p>
        <div class="p-2 bg-slate-50 rounded-lg text-slate-600">
          ${r.damage_type} • งบประมาณ <b>฿${r.estimated_budget.toLocaleString()}</b>
        </div>
      </div>

      <div class="flex gap-2 pt-2 border-t">
        <button onclick="openDetailModal(${r.id})" class="flex-1 py-2 bg-slate-100 hover:bg-slate-200 rounded-xl text-xs font-medium">
          ดูรายละเอียด
        </button>
        ${r.status === "กำลังซ่อม" ? `
          <button onclick="openSubmitModal(${r.id})" class="flex-1 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-semibold">
            ส่งงานซ่อม
          </button>
        ` : ""}
      </div>
    </div>
  `).join("");
}

function openSubmitModal(id) {
  document.getElementById("submit-report-id").value = id;
  document.getElementById("submit-note").value = "";
  document.getElementById("submit-image").value = "";
  document.getElementById("submit-preview").classList.add("hidden");
  selectedAfterSample = "";
  openModal("modal-submit");
}

function previewAfterImage(event) {
  const file = event.target.files[0];
  if (!file) return;
  selectedAfterSample = "";
  const img = document.getElementById("submit-preview");
  img.src = URL.createObjectURL(file);
  img.classList.remove("hidden");
}

function pickSampleAfter(url) {
  selectedAfterSample = url;
  document.getElementById("submit-image").value = "";
  const img = document.getElementById("submit-preview");
  img.src = url;
  img.classList.remove("hidden");
}

async function confirmSubmitRepair(event) {
  event.preventDefault();
  const id = document.getElementById("submit-report-id").value;
  const formData = new FormData();
  formData.append("repair_note", document.getElementById("submit-note").value);

  const fileInput = document.getElementById("submit-image");
  if (fileInput.files.length > 0) {
    formData.append("image", fileInput.files[0]);
  } else if (selectedAfterSample) {
    formData.append("sample_image", selectedAfterSample);
  }

  const res = await fetch(`/api/reports/${id}/submit`, { method: "POST", body: formData });
  if (res.ok) {
    closeModal("modal-submit");
    alert("ส่งมอบงานเรียบร้อยแล้ว!");
    loadTechnicianReports();
  }
}

// ============================================================
// 6. Modal ดูรายละเอียด & รีวิวความพึงพอใจ
// ============================================================
function openDetailModal(id) {
  const r = allReportsCache.find((item) => item.id === id);
  if (!r) return;

  document.getElementById("detail-title").innerHTML = `เคส #${r.id} ${statusBadge(r.status)}`;
  document.getElementById("detail-body").innerHTML = `
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div>
        <div class="text-xs font-semibold text-slate-500 mb-1">ภาพก่อนซ่อม</div>
        <img src="${r.before_image}" class="w-full h-44 object-cover rounded-xl border" />
      </div>
      <div>
        <div class="text-xs font-semibold text-emerald-700 mb-1">ภาพหลังซ่อม</div>
        ${r.after_image
          ? `<img src="${r.after_image}" class="w-full h-44 object-cover rounded-xl border" />`
          : `<div class="w-full h-44 bg-slate-100 rounded-xl flex items-center justify-center text-xs text-slate-400">ยังไม่มีภาพหลังซ่อม</div>`
        }
      </div>
    </div>
    <div class="bg-slate-50 p-3.5 rounded-xl space-y-1 text-xs">
      <div><b>สถานที่:</b> ${r.location}</div>
      <div><b>รายละเอียด:</b> ${r.description}</div>
      <div><b>ผู้แจ้ง:</b> ${r.reporter_name || "-"} • <b>วันที่แจ้ง:</b> ${r.created_at}</div>
      <div><b>ประเมินเบื้องต้น:</b> ${r.damage_type} (ความรุนแรง: ${r.severity} • งบประมาณ ฿${r.estimated_budget.toLocaleString()})</div>
      <div><b>ทีมช่างผู้รับผิดชอบ:</b> ${r.technician_name || "ยังไม่มอบหมาย"}</div>
      ${r.repair_note ? `<div><b>บันทึกจากช่าง:</b> ${r.repair_note}</div>` : ""}
      ${r.rating ? `<div class="text-amber-600"><b>รีวิวจากประชาชน:</b> ${"★".repeat(r.rating)} "${r.feedback || "-"}"</div>` : ""}
    </div>
  `;

  // ถ้าเป็นเจ้าหน้าที่และสถานะคือ 'รอตรวจรับ' ให้แสดงปุ่มอนุมัติ/ส่งกลับแก้
  const actions = document.getElementById("detail-actions");
  if (currentUser.role === "authority" && r.status === "รอตรวจรับ") {
    actions.innerHTML = `
      <button onclick="reviewCase(${r.id}, 'revise')" class="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold rounded-xl">
        ส่งกลับให้ช่างแก้ไข
      </button>
      <button onclick="reviewCase(${r.id}, 'pass')" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded-xl">
        ตรวจรับผ่าน & ปิดงาน
      </button>
    `;
  } else {
    actions.innerHTML = `
      <button onclick="closeModal('modal-detail')" class="px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-700 text-xs rounded-xl">
        ปิดหน้าต่าง
      </button>
    `;
  }

  openModal("modal-detail");
}

function openFeedbackModal(id) {
  document.getElementById("fb-report-id").value = id;
  document.getElementById("fb-rating").value = "5";
  document.getElementById("fb-comment").value = "";
  openModal("modal-feedback");
}

async function confirmFeedback(event) {
  event.preventDefault();
  const id = document.getElementById("fb-report-id").value;
  const rating = Number(document.getElementById("fb-rating").value);
  const feedback = document.getElementById("fb-comment").value;

  const res = await fetch(`/api/reports/${id}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rating, feedback }),
  });
  if (res.ok) {
    closeModal("modal-feedback");
    alert("ขอบคุณสำหรับคะแนนความพึงพอใจ!");
    loadCitizenReports();
  }
}
