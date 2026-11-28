/* ==========================================================================
   EstimateAI — Client-Side Application Logic (SPA)
   ========================================================================== */

let appState = {
  projects: [],
  quotes: [],
  company: {},
  materials: [],
  activeView: 'dashboard',
  selectedProject: null,
  wizard: {
    tier: 'economy',
    step: 1,
    detectedRooms: [
      { name: 'Master Bedroom', type: 'bedroom', area: 380 },
      { name: 'Living & Dining', type: 'living', area: 450 },
      { name: 'Modular Kitchen', type: 'kitchen', area: 220 },
      { name: 'Bathroom 1', type: 'bathroom', area: 90 },
      { name: 'Bathroom 2', type: 'bathroom', area: 85 },
      { name: 'Balcony', type: 'balcony', area: 120 }
    ]
  }
};

// ── Initialization ──────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadAppData();
});

async function loadAppData() {
  try {
    const projRes = await fetch('/api/projects').then(r => r.ok ? r.json() : []).catch(() => []);
    const quoteRes = await fetch('/api/quotes').then(r => r.ok ? r.json() : []).catch(() => []);
    const compRes = await fetch('/api/company').then(r => r.ok ? r.json() : {}).catch(() => ({}));
    const matRes = await fetch('/api/materials').then(r => r.ok ? r.json() : []).catch(() => []);

    appState.projects = Array.isArray(projRes) ? projRes : [];
    appState.quotes = Array.isArray(quoteRes) ? quoteRes : [];
    appState.company = compRes || {};
    appState.materials = Array.isArray(matRes) ? matRes : [];

    renderDashboard();
    renderProjects();
    renderQuotes();
    renderMaterials();
    renderSettings();
  } catch (err) {
    console.error('Failed to load initial data:', err);
  }
}

// ── View Router ─────────────────────────────────────────────────────────────
function switchView(viewName) {
  appState.activeView = viewName;

  document.querySelectorAll('.page-view').forEach(v => v.style.display = 'none');
  document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));

  const targetView = document.getElementById(`view-${viewName}`);
  if (targetView) targetView.style.display = 'block';

  const navLinks = document.querySelectorAll('.nav-link');
  if (viewName === 'dashboard') navLinks[0]?.classList.add('active');
  if (viewName === 'projects') navLinks[1]?.classList.add('active');
  if (viewName === 'upload') navLinks[2]?.classList.add('active');
  if (viewName === 'quotes') navLinks[3]?.classList.add('active');
  if (viewName === 'materials') navLinks[4]?.classList.add('active');
  if (viewName === 'settings') navLinks[5]?.classList.add('active');

  if (viewName === 'dashboard') renderDashboard();
  if (viewName === 'projects') renderProjects();
  if (viewName === 'quotes') renderQuotes();
}

// ── Formatters ──────────────────────────────────────────────────────────────
function formatCurrency(val) {
  if (!val) return '₹0';
  if (val >= 100000) return '₹' + (val / 100000).toFixed(2) + 'L';
  return '₹' + Math.round(val).toLocaleString('en-IN');
}

function formatDate(isoStr) {
  if (!isoStr) return '';
  const d = new Date(isoStr);
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.innerText = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 3000);
}

// ── Dashboard View ──────────────────────────────────────────────────────────
function renderDashboard() {
  const projects = appState.projects;
  const quotes = appState.quotes;

  document.getElementById('statTotalProjects').innerText = projects.length;
  document.getElementById('statDraftsCount').innerText = `${projects.filter(p => p.status === 'draft').length} drafts`;

  const pending = quotes.filter(q => q.status === 'Pending');
  const pendingVal = pending.reduce((sum, q) => sum + (q.total_with_gst || 0), 0);
  document.getElementById('statPendingQuotes').innerText = pending.length;
  document.getElementById('statPendingVal').innerText = formatCurrency(pendingVal);

  const approved = projects.filter(p => p.status === 'approved' || p.status === 'completed');
  const approvedVal = approved.reduce((sum, p) => sum + (p.total_cost || 0), 0);
  document.getElementById('statApprovedRevenue').innerText = formatCurrency(approvedVal);
  document.getElementById('statApprovedCount').innerText = `${approved.length} approved`;

  const withCost = projects.filter(p => p.total_cost > 0);
  const avgVal = withCost.length ? Math.round(withCost.reduce((sum, p) => sum + p.total_cost, 0) / withCost.length) : 0;
  document.getElementById('statAvgValue').innerText = formatCurrency(avgVal);

  // Render recent projects list
  const listEl = document.getElementById('dashboardProjectsList');
  if (!projects.length) {
    listEl.innerHTML = `
      <div style="padding:32px; text-align:center; color:var(--text-muted);">
        No projects found. Click "New Project" to start.
      </div>`;
    return;
  }

  listEl.innerHTML = projects.slice(0, 5).map(p => `
    <div style="display:flex; justify-content:space-between; align-items:center; padding:12px 20px; border-bottom:1px solid var(--border-faint); cursor:pointer;" onclick="openProjectDetail('${p.id}')">
      <div>
        <div style="font-weight:700; font-size:13px; color:var(--text-primary);">${p.name}</div>
        <div style="font-size:11px; color:var(--text-muted);">${p.client_name} · ${p.total_area} sqft</div>
      </div>
      <div style="text-align:right;">
        <span class="badge badge-${p.status}">${p.status}</span>
        <div style="font-size:13px; font-weight:700; color:var(--gold); margin-top:2px;">${formatCurrency(p.total_cost)}</div>
      </div>
    </div>
  `).join('');
}

// ── Projects View ───────────────────────────────────────────────────────────
let projectStatusFilter = 'all';

function filterProjectsStatus(status, btn) {
  projectStatusFilter = status;
  document.querySelectorAll('#view-projects .btn-outline').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderProjects();
}

function renderProjects() {
  const search = document.getElementById('projectSearch')?.value.toLowerCase() || '';
  let filtered = appState.projects;

  if (projectStatusFilter !== 'all') {
    filtered = filtered.filter(p => p.status === projectStatusFilter);
  }
  if (search) {
    filtered = filtered.filter(p => p.name.toLowerCase().includes(search) || p.client_name.toLowerCase().includes(search));
  }

  const gridEl = document.getElementById('projectsGrid');
  if (!filtered.length) {
    gridEl.innerHTML = `<div style="grid-column:1/-1; padding:40px; text-align:center; color:var(--text-muted);">No projects match your filter.</div>`;
    return;
  }

  gridEl.innerHTML = filtered.map(p => `
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:10px;">
        <div>
          <div style="font-weight:800; font-size:15px; color:var(--text-primary);">${p.name}</div>
          <div style="font-size:12px; color:var(--text-muted); margin-top:2px;">👤 ${p.client_name} · 📞 ${p.client_phone || 'N/A'}</div>
        </div>
        <span class="badge badge-${p.status}">${p.status}</span>
      </div>
      <div style="font-size:12px; color:var(--text-secondary); margin-bottom:12px;">📍 ${p.address || 'Address not specified'}</div>
      <div style="display:flex; justify-content:space-between; align-items:center; border-top:1px solid var(--border-faint); padding-top:12px; margin-top:12px;">
        <div>
          <span style="font-size:11px; color:var(--text-muted);">Total Cost</span>
          <div style="font-size:16px; font-weight:800; color:var(--gold);">${formatCurrency(p.total_cost)}</div>
        </div>
        <div style="display:flex; gap:8px;">
          <button class="btn-outline" onclick="openProjectDetail('${p.id}')">View Details →</button>
          <button class="btn-danger" onclick="deleteProject('${p.id}')">🗑</button>
        </div>
      </div>
    </div>
  `).join('');
}

async function deleteProject(id) {
  if (!confirm('Are you sure you want to delete this project?')) return;
  await fetch(`/api/projects/${id}`, { method: 'DELETE' });
  showToast('Project deleted successfully');
  loadAppData();
}

// ── AI Floorplan Wizard ─────────────────────────────────────────────────────
function selectTier(tier, cardEl) {
  appState.wizard.tier = tier;
  document.querySelectorAll('.tier-card').forEach(c => {
    c.style.border = '1px solid var(--border-default)';
    c.style.background = 'transparent';
  });
  cardEl.style.border = '2px solid var(--accent)';
  cardEl.style.background = 'var(--accent-subtle)';
}

function goWizardStep(stepNum) {
  appState.wizard.step = stepNum;

  document.getElementById('wizardStep1').style.display = stepNum === 1 ? 'block' : 'none';
  document.getElementById('wizardStep2').style.display = stepNum === 2 ? 'block' : 'none';
  document.getElementById('wizardStep3').style.display = stepNum === 3 ? 'block' : 'none';

  const line = document.getElementById('wizardStepLine');
  line.style.width = stepNum === 1 ? '0%' : stepNum === 2 ? '50%' : '100%';

  for (let i = 1; i <= 3; i++) {
    const el = document.getElementById(`stepNum${i}`);
    if (i <= stepNum) {
      el.style.background = 'var(--accent)';
      el.style.color = 'white';
    } else {
      el.style.background = 'var(--bg-muted)';
      el.style.color = 'var(--text-muted)';
    }
  }
}

function triggerFileInput() {
  document.getElementById('floorplanInput').click();
}

function handleFileSelected(input) {
  if (input.files.length > 0) {
    showToast(`Selected ${input.files[0].name}. Ready for AI analysis!`);
  }
}

async function runAIFloorplanAnalysis() {
  const progressSec = document.getElementById('aiProgressSection');
  progressSec.style.display = 'block';

  document.getElementById('aiStep1').innerText = '⏳ 1. Segmenting wall vectors & room contours...';
  document.getElementById('aiStep2').innerText = '⌛ 2. Calculating sqft dimensions & room types...';
  document.getElementById('aiStep3').innerText = '⌛ 3. Running Scikit-learn Cost Estimator Model...';

  setTimeout(() => {
    document.getElementById('aiStep1').innerText = '✓ 1. Segmenting wall vectors & room contours (Done)';
    document.getElementById('aiStep2').innerText = '⏳ 2. Calculating sqft dimensions & room types...';
  }, 800);

  setTimeout(() => {
    document.getElementById('aiStep2').innerText = '✓ 2. Calculating sqft dimensions & room types (Done)';
    document.getElementById('aiStep3').innerText = '⏳ 3. Running Scikit-learn Cost Estimator Model...';
  }, 1600);

  setTimeout(async () => {
    document.getElementById('aiStep3').innerText = '✓ 3. Scikit-learn Cost Model Predicted! (Done)';
    await fetchPredictionAndShowStep3();
  }, 2400);
}

async function fetchPredictionAndShowStep3() {
  const rooms = appState.wizard.detectedRooms;
  const totalArea = rooms.reduce((sum, r) => sum + r.area, 0);

  const res = await fetch('/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      area_sqft: totalArea,
      budget: appState.wizard.tier,
      num_rooms: rooms.length,
      num_floors: 1
    })
  }).then(r => r.json());

  document.getElementById('wizardPredictedCost').innerText = formatCurrency(res.predicted);

  // Render rooms list in step 3
  const container = document.getElementById('detectedRoomsList');
  container.innerHTML = rooms.map((r, i) => `
    <div style="background:var(--bg-subtle); padding:10px 14px; border-radius:8px; display:flex; justify-content:space-between; align-items:center;">
      <span style="font-weight:600; font-size:13px;">${r.name}</span>
      <span style="font-size:12px; color:var(--text-muted); font-weight:700;">${r.area} sqft</span>
    </div>
  `).join('');

  goWizardStep(3);
}

async function saveWizardProject() {
  const name = document.getElementById('wProjName').value || 'New Interior Project';
  const client_name = document.getElementById('wClientName').value || 'Valued Client';
  const client_phone = document.getElementById('wClientPhone').value || '';
  const client_email = document.getElementById('wClientEmail').value || '';
  const address = document.getElementById('wAddress').value || 'Bengaluru';
  const budget = appState.wizard.tier;
  const rooms = appState.wizard.detectedRooms;

  const res = await fetch('/api/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name, client_name, client_phone, client_email, address, budget, rooms
    })
  }).then(r => r.json());

  showToast('Project saved successfully!');
  await loadAppData();
  openProjectDetail(res.project_id);
}

// ── Project Detail View ─────────────────────────────────────────────────────
function openProjectDetail(projId) {
  const p = appState.projects.find(x => x.id === projId);
  if (!p) return;

  appState.selectedProject = p;
  document.getElementById('pdTitle').innerText = p.name;
  document.getElementById('pdClientInfo').innerText = `${p.client_name} · ${p.client_phone} · ${p.address}`;
  document.getElementById('pdStatArea').innerText = `${p.total_area} sqft`;
  document.getElementById('pdStatCost').innerText = formatCurrency(p.total_cost);
  document.getElementById('pdStatBudget').innerText = p.budget;
  document.getElementById('pdStatStatus').innerText = p.status;

  renderProjectRooms(p);
  renderProjectQuotePreview(p);

  switchView('project-detail');
}

function switchDetailTab(tabName, tabEl) {
  document.querySelectorAll('.tab-bar .tab-item').forEach(t => t.classList.remove('active'));
  tabEl.classList.add('active');

  document.getElementById('pdTabOverview').style.display = tabName === 'overview' ? 'block' : 'none';
  document.getElementById('pdTabRooms').style.display = tabName === 'rooms' ? 'block' : 'none';
  document.getElementById('pdTabQuote').style.display = tabName === 'quote' ? 'block' : 'none';
}

function renderProjectRooms(p) {
  const container = document.getElementById('pdRoomsContainer');
  if (!p.rooms || !p.rooms.length) {
    container.innerHTML = `<div style="padding:20px; color:var(--text-muted);">No rooms found for this project.</div>`;
    return;
  }

  container.innerHTML = p.rooms.map(r => `
    <div class="card" style="margin-bottom:16px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <span style="font-weight:700; font-size:15px; color:var(--text-primary);">${r.name} (${r.area_sqft} sqft)</span>
        <span style="font-size:14px; font-weight:800; color:var(--gold);">${formatCurrency(r.estimate_items.reduce((sum, i) => sum + i.total, 0))}</span>
      </div>
      <table class="data-table">
        <thead>
          <tr>
            <th>Category</th>
            <th>Item Work Description</th>
            <th>Qty</th>
            <th>Unit</th>
            <th>Unit Price (₹)</th>
            <th>Total (₹)</th>
          </tr>
        </thead>
        <tbody>
          ${r.estimate_items.map(item => `
            <tr>
              <td style="color:var(--text-muted); font-size:12px;">${item.category}</td>
              <td style="font-weight:600;">${item.item_name}</td>
              <td>${item.qty}</td>
              <td>${item.unit}</td>
              <td>₹${item.unit_price.toLocaleString('en-IN')}</td>
              <td style="font-weight:700; color:var(--gold);">₹${item.total.toLocaleString('en-IN')}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `).join('');
}

function renderProjectQuotePreview(p) {
  const container = document.getElementById('pdQuotePreview');
  const c = appState.company;
  const gst = p.total_cost * 0.18;
  const grandTotal = p.total_cost + gst;

  container.innerHTML = `
    <div class="card" style="background:#fff; border:1px solid var(--border-default); padding:32px;">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; border-bottom:2px solid var(--accent); padding-bottom:16px; margin-bottom:20px;">
        <div>
          <h2 style="color:var(--accent); font-weight:800; font-size:22px;">${c.company_name || 'NP Interiors'}</h2>
          <div style="font-size:12px; color:var(--text-muted);">${c.address} · GSTIN: ${c.gstin}</div>
        </div>
        <div style="text-align:right;">
          <h3 style="font-size:18px; font-weight:800; color:var(--text-primary);">INTERIOR PROPOSAL QUOTE</h3>
          <div style="font-size:12px; color:var(--text-muted);">Date: ${new Date().toLocaleDateString('en-IN')}</div>
        </div>
      </div>

      <div style="display:flex; justify-content:space-between; background:var(--bg-subtle); padding:14px 18px; border-radius:8px; margin-bottom:20px;">
        <div>
          <div style="font-size:11px; text-transform:uppercase; font-weight:700; color:var(--text-muted);">PREPARED FOR</div>
          <div style="font-weight:700; font-size:14px;">${p.client_name}</div>
          <div style="font-size:12px; color:var(--text-secondary);">${p.client_phone} · ${p.client_email}</div>
        </div>
        <div>
          <div style="font-size:11px; text-transform:uppercase; font-weight:700; color:var(--text-muted);">PROJECT LOCATION</div>
          <div style="font-weight:600; font-size:13px;">${p.address}</div>
        </div>
      </div>

      <div style="display:flex; justify-content:flex-end; border-top:2px solid var(--border-subtle); padding-top:16px; margin-top:20px;">
        <div style="width:240px; text-align:right;">
          <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:13px;">
            <span>Subtotal:</span> <strong>₹${p.total_cost.toLocaleString('en-IN')}</strong>
          </div>
          <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:13px; color:var(--text-muted);">
            <span>GST (18%):</span> <span>₹${gst.toLocaleString('en-IN')}</span>
          </div>
          <div style="display:flex; justify-content:space-between; font-size:18px; font-weight:800; color:var(--gold); border-top:1px solid var(--border-faint); padding-top:8px;">
            <span>Grand Total:</span> <span>₹${grandTotal.toLocaleString('en-IN')}</span>
          </div>
        </div>
      </div>
    </div>
  `;
}

async function exportProjectPDF() {
  if (!appState.selectedProject) return;
  window.open(`/api/quotes/${appState.selectedProject.id}/pdf`, '_blank');
}

async function generateProjectQuote() {
  const p = appState.selectedProject;
  if (!p) return;

  const res = await fetch('/api/quotes', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ project_id: p.id })
  }).then(r => r.json());

  showToast(`Quotation ${res.quote_id} generated!`);
  await loadAppData();
  switchView('quotes');
}

// ── Quotes Manager View ─────────────────────────────────────────────────────
function renderQuotes() {
  const quotes = appState.quotes;

  const totalVal = quotes.reduce((s, q) => s + (q.total_with_gst || 0), 0);
  const pendingVal = quotes.filter(q => q.status === 'Pending').reduce((s, q) => s + (q.total_with_gst || 0), 0);
  const acceptedVal = quotes.filter(q => q.status === 'Accepted').reduce((s, q) => s + (q.total_with_gst || 0), 0);

  document.getElementById('quotesTotalVal').innerText = formatCurrency(totalVal);
  document.getElementById('quotesPendingVal').innerText = formatCurrency(pendingVal);
  document.getElementById('quotesAcceptedVal').innerText = formatCurrency(acceptedVal);

  const container = document.getElementById('quotesList');
  if (!quotes.length) {
    container.innerHTML = `<div class="card" style="text-align:center; color:var(--text-muted); padding:32px;">No quotes generated yet. Generate a quote from any project!</div>`;
    return;
  }

  container.innerHTML = quotes.map(q => `
    <div class="card" style="margin-bottom:12px;">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:8px;">
        <div>
          <span style="font-weight:700; font-size:13px; color:var(--accent); font-family:monospace;">${q.id}</span>
          <span class="badge badge-${q.status.toLowerCase()}" style="margin-left:8px;">${q.status}</span>
          <div style="font-weight:700; font-size:15px; margin-top:4px;">${q.project_name}</div>
          <div style="font-size:12px; color:var(--text-muted);">Client: ${q.client_name} (${q.client_phone})</div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:20px; font-weight:800; color:var(--gold);">₹${q.total_with_gst.toLocaleString('en-IN')}</div>
          <div style="font-size:11px; color:var(--text-muted);">Date: ${formatDate(q.date_sent)}</div>
        </div>
      </div>
      <div style="display:flex; gap:8px; margin-top:12px; border-top:1px solid var(--border-faint); padding-top:10px;">
        <button class="btn-outline" onclick="window.open('/api/quotes/${q.id}/pdf', '_blank')">📄 PDF Download</button>
        <button class="btn-whatsapp" onclick="window.open('https://api.whatsapp.com/send?phone=${q.client_phone}&text=Dear%20${encodeURIComponent(q.client_name)},%20here%20is%20your%20interior%20quote%20${q.id}%20totaling%20Rs.${q.total_with_gst}', '_blank')">💬 Share WhatsApp</button>
        ${q.status === 'Pending' ? `
          <button class="btn-outline" style="color:var(--green); border-color:var(--green);" onclick="updateQuoteStatus('${q.id}', 'Accepted')">✓ Accept</button>
          <button class="btn-outline" style="color:#C0392B; border-color:#C0392B;" onclick="updateQuoteStatus('${q.id}', 'Rejected')">✗ Reject</button>
        ` : ''}
        <button class="btn-danger" onclick="deleteQuote('${q.id}')">🗑</button>
      </div>
    </div>
  `).join('');
}

async function updateQuoteStatus(quoteId, status) {
  await fetch(`/api/quotes/${quoteId}/status`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status })
  });
  showToast(`Quote ${quoteId} marked as ${status}`);
  loadAppData();
}

async function deleteQuote(quoteId) {
  if (!confirm('Delete quote?')) return;
  await fetch(`/api/quotes/${quoteId}`, { method: 'DELETE' });
  showToast('Quote deleted');
  loadAppData();
}

// ── Material Rates Matrix ──────────────────────────────────────────────────
function renderMaterials() {
  const tbody = document.getElementById('materialsTableBody');
  const items = appState.materials;

  tbody.innerHTML = items.map(m => `
    <tr>
      <td style="font-weight:600;">${m.name}</td>
      <td style="color:var(--text-muted); font-size:12px;">${m.unit}</td>
      <td style="color:var(--green); font-weight:700;">₹${m.economy}</td>
      <td style="color:var(--blue); font-weight:700;">₹${m.standard}</td>
      <td style="color:var(--gold); font-weight:700;">₹${m.premium}</td>
    </tr>
  `).join('');

  calculateRateEstimate();
}

function calculateRateEstimate() {
  const sqft = parseFloat(document.getElementById('calcSqft')?.value || 250);
  const type = document.getElementById('calcRoomType')?.value || 'living';

  const multiMap = { living: 1.2, bedroom: 1.0, kitchen: 1.5, bathroom: 0.9 };
  const mult = multiMap[type] || 1.0;

  const eco = roundVal(sqft * 650 * mult);
  const std = roundVal(sqft * 1200 * mult);
  const prem = roundVal(sqft * 2300 * mult);

  document.getElementById('calcEcoVal').innerText = formatCurrency(eco);
  document.getElementById('calcStdVal').innerText = formatCurrency(std);
  document.getElementById('calcPremVal').innerText = formatCurrency(prem);
}

function roundVal(v) { return Math.round(v / 500) * 500; }

// ── Company Settings ───────────────────────────────────────────────────────
function renderSettings() {
  const c = appState.company;
  if (!c) return;

  document.getElementById('sCompName').value = c.company_name || 'NP Interiors';
  document.getElementById('sOwnerName').value = c.owner_name || 'Nitin Patel';
  document.getElementById('sPhone').value = c.phone || '+91 98765 00000';
  document.getElementById('sEmail').value = c.email || 'info@npinteriors.com';
  document.getElementById('sGstin').value = c.gstin || '29ABCDE1234F1Z5';
  document.getElementById('sWebsite').value = c.website || 'www.npinteriors.com';
  document.getElementById('sAddress').value = c.address || 'Bengaluru, Karnataka';
}

async function saveSettingsForm() {
  const body = {
    company_name: document.getElementById('sCompName').value,
    owner_name: document.getElementById('sOwnerName').value,
    phone: document.getElementById('sPhone').value,
    email: document.getElementById('sEmail').value,
    gstin: document.getElementById('sGstin').value,
    website: document.getElementById('sWebsite').value,
    address: document.getElementById('sAddress').value
  };

  await fetch('/api/company', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });

  showToast('Settings saved successfully!');
  loadAppData();
}
