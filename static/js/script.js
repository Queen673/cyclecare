// ================================================================
//  CycleCare – Complete Frontend (with Messages)
// ================================================================

const API_BASE = '/api';
let calendarInstance = null;
let chartInstance = null;
let predictionData = null;
let profileData = null;
let translations = {};
let currentLang = localStorage.getItem('lang') || 'en';

// ---- Toast ----
const toast = document.createElement('div');
toast.id = 'toast';
toast.className = 'toast';
document.body.appendChild(toast);
function showToast(msg, duration = 3000) {
    toast.textContent = msg;
    toast.classList.add('show');
    clearTimeout(toast._hide);
    toast._hide = setTimeout(() => toast.classList.remove('show'), duration);
}

// ---- API ----
async function apiCall(endpoint, method = 'GET', body = null) {
    const opts = { method, headers: { 'Content-Type': 'application/json' } };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(API_BASE + endpoint, opts);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'API error');
    return data;
}

// ---- Language ----
async function loadTranslations(lang) {
    try {
        const res = await fetch(`/static/i18n/${lang}.json`);
        translations = await res.json();
        currentLang = lang;
        applyTranslations();
        localStorage.setItem('lang', lang);
        document.querySelectorAll('.lang-btn').forEach(b => b.classList.remove('active'));
        document.querySelector(`.lang-btn[data-lang="${lang}"]`).classList.add('active');
        // Refresh dynamic content
        if (document.querySelector('.female-dashboard')) loadDashboard();
        else if (document.querySelector('.male-dashboard')) loadMaleDashboard();
        if (document.getElementById('page-conceive').classList.contains('active')) loadConceive();
        if (document.getElementById('page-learn').classList.contains('active')) loadLearn();
        if (document.getElementById('page-history').classList.contains('active')) loadHistory();
        if (document.getElementById('page-actions').classList.contains('active')) loadActions();
        if (document.getElementById('page-messages').classList.contains('active')) loadMessages();
    } catch (e) { console.warn('Translation error', e); }
}
function applyTranslations() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.dataset.i18n;
        if (translations[key]) {
            if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                el.placeholder = translations[key];
            } else {
                el.textContent = translations[key];
            }
        }
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.dataset.i18nPlaceholder;
        if (translations[key]) el.placeholder = translations[key];
    });
}
document.querySelectorAll('.lang-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        loadTranslations(this.dataset.lang);
    });
});
loadTranslations(currentLang);

// ---- Helpers ----
function toDateStr(d) {
    const date = new Date(d);
    return date.getFullYear() + '-' + String(date.getMonth()+1).padStart(2,'0') + '-' + String(date.getDate()).padStart(2,'0');
}
function isBetween(date, start, end) {
    const d = toDateStr(date);
    return d >= toDateStr(start) && d <= toDateStr(end);
}
function isSameDay(d1, d2) {
    return toDateStr(d1) === toDateStr(d2);
}

// ---- Navigation ----
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', function() {
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        this.classList.add('active');
        const page = this.dataset.page;
        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
        document.getElementById('page-' + page).classList.add('active');
        // Load content
        if (page === 'history') loadHistory();
        if (page === 'actions') loadActions();
        if (page === 'learn') loadLearn();
        if (page === 'conceive') loadConceive();
        if (page === 'messages') loadMessages();   // <-- ADD THIS
        if (page === 'dashboard') {
            if (document.querySelector('.female-dashboard')) loadDashboard();
            else if (document.querySelector('.male-dashboard')) loadMaleDashboard();
        }
    });
});

// ---- Female Dashboard ----
async function loadDashboard() {
    try {
        const userData = await apiCall('/user');
        profileData = userData.profile;
        const pred = await apiCall('/prediction');
        predictionData = pred;
        if (pred && pred.next_period) {
            document.getElementById('dashCycleDay').textContent = pred.cycle_day || '--';
            document.getElementById('dashNextPeriod').textContent = pred.next_period || '--';
            document.getElementById('dashOvulation').textContent = pred.ovulation_day || '--';
            document.getElementById('dashFertileWindow').textContent =
                (pred.fertile_window_start ? pred.fertile_window_start + ' to ' + pred.fertile_window_end : '--');
            updatePhase(pred.cycle_day);
            updateDailyTip(pred.cycle_day);
            const total = pred.avg_cycle_length || 28;
            const day = pred.cycle_day || 0;
            const pct = Math.min((day / total) * 100, 100);
            document.getElementById('cycleProgressFill').style.width = pct + '%';
            document.getElementById('dashCycleDayProgress').textContent = day;
            document.getElementById('dashTotalDays').textContent = total;
        }
        await loadStats();
        await loadCharts();
        await loadCalendar();
        await checkAutoPrompt();
        loadMessages(); // update badge after loading dashboard
    } catch (e) { console.warn('Dashboard error', e); }
}

function updatePhase(cycleDay) {
    const el = document.getElementById('phaseIndicator');
    const desc = document.getElementById('phaseDescription');
    let phase, descText, color;
    if (cycleDay <= 5) { phase='🩸 Menstruation'; descText='Your period – rest and hydrate.'; color='#FF4444'; }
    else if (cycleDay <= 13) { phase='🌱 Follicular Phase'; descText='Your body is preparing an egg.'; color='#6B2F8A'; }
    else if (cycleDay === 14) { phase='🥚 Ovulation Day'; descText='Your most fertile day.'; color='#D4AF37'; }
    else if (cycleDay <= 20) { phase='🌙 Luteal Phase'; descText='After ovulation.'; color='#B388D4'; }
    else { phase='🌸 Pre‑menstrual'; descText='Your next period is coming soon.'; color='#FF8A80'; }
    el.textContent = phase;
    el.style.backgroundColor = color;
    el.style.color = '#0A0A0A';
    desc.textContent = descText;
}

function updateDailyTip(cycleDay) {
    const tipEl = document.getElementById('dailyTip');
    const tips = [
        '🩸 Your period has started. Rest and hydrate.',
        '🌱 You are in the follicular phase. Your fertile window is approaching.',
        '💕 Your fertile window is near. Start tracking cervical mucus.',
        '🥚 Today is ovulation day – your most fertile day!',
        '🌙 Ovulation has passed. You are in the luteal phase.',
        '🌸 Your next period is coming soon. Take care of yourself.'
    ];
    let idx = 0;
    if (cycleDay <= 5) idx=0;
    else if (cycleDay <= 10) idx=1;
    else if (cycleDay <= 13) idx=2;
    else if (cycleDay === 14) idx=3;
    else if (cycleDay <= 20) idx=4;
    else idx=5;
    tipEl.textContent = tips[idx];
}

async function loadStats() {
    try {
        const data = await apiCall('/stats');
        document.getElementById('avgCycleLength').textContent = data.avg_cycle_length || 0;
        document.getElementById('avgPeriodDuration').textContent = data.avg_period_duration || 0;
        if (data.last_period_start && data.avg_cycle_length_profile) {
            const nextPeriod = new Date(data.last_period_start);
            nextPeriod.setDate(nextPeriod.getDate() + data.avg_cycle_length_profile);
            const days = Math.ceil((nextPeriod - new Date()) / (1000*60*60*24));
            document.getElementById('daysUntilPeriod').textContent = days > 0 ? days : '0';
        } else {
            document.getElementById('daysUntilPeriod').textContent = 'No data';
        }
    } catch (e) { console.warn('Stats error', e); }
}

async function loadCharts() {
    try {
        const data = await apiCall('/symptoms');
        const symptoms = data.symptoms || [];
        const container = document.getElementById('symptomChartContainer');
        if (symptoms.length === 0) {
            container.innerHTML = '<p style="color:#B388D4; text-align:center; padding:20px;" data-i18n="no_symptoms">Log symptoms to see trends.</p>';
            applyTranslations();
            return;
        }
        container.innerHTML = '<canvas id="symptomChart"></canvas>';
        symptoms.sort((a,b) => new Date(a.date) - new Date(b.date));
        const labels = symptoms.map(s => s.date);
        const sets = [
            { label: 'Mood', data: symptoms.map(s => s.mood || 0), color: '#D4AF37' },
            { label: 'Cramps', data: symptoms.map(s => s.cramps || 0), color: '#FF4444' },
            { label: 'Headache', data: symptoms.map(s => s.headache || 0), color: '#FF8A80' },
            { label: 'Bloating', data: symptoms.map(s => s.bloating || 0), color: '#6B2F8A' },
            { label: 'Fatigue', data: symptoms.map(s => s.fatigue || 0), color: '#B388D4' }
        ];
        const ctx = document.getElementById('symptomChart').getContext('2d');
        if (chartInstance) chartInstance.destroy();
        chartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: sets.map(s => ({
                    label: s.label,
                    data: s.data,
                    borderColor: s.color,
                    backgroundColor: s.color + '33',
                    fill: true,
                    tension: 0.3
                }))
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { labels: { color: '#D4B8E0' } } },
                scales: { x: { ticks: { color: '#B388D4', maxTicksLimit: 10 } }, y: { ticks: { color: '#B388D4' }, min: 0, max: 6 } }
            }
        });
    } catch (e) { console.warn('Chart error', e); }
}

// ---- Calendar ----
async function loadCalendar() {
    if (calendarInstance) calendarInstance.destroy();
    const el = document.getElementById('calendar');
    const cycles = await apiCall('/cycles');
    const events = cycles.cycles.map(c => ({
        title: '🩸 Period',
        start: c.start_date,
        end: c.end_date ? new Date(new Date(c.end_date).getTime() + 86400000) : null,
        color: '#FF4444',
        allDay: true
    }));
    try {
        const pred = await apiCall('/prediction');
        if (pred && pred.ovulation_day) {
            events.push({ title: '🥚 Ovulation', start: pred.ovulation_day, color: '#D4AF37', allDay: true });
            if (pred.fertile_window_start && pred.fertile_window_end) {
                events.push({
                    title: '💕 Fertile Window',
                    start: pred.fertile_window_start,
                    end: new Date(new Date(pred.fertile_window_end).getTime() + 86400000),
                    color: '#B388D4',
                    textColor: '#0A0A0A',
                    allDay: true
                });
            }
        }
    } catch (e) {}
    if (!profileData) {
        try { const u = await apiCall('/user'); profileData = u.profile; } catch(e) {}
    }
    if (!predictionData) {
        try { predictionData = await apiCall('/prediction'); } catch(e) {}
    }
    let periodStart, periodEnd, ovulationDay, fertileStart, fertileEnd;
    if (profileData && profileData.last_period_start) {
        periodStart = new Date(profileData.last_period_start);
        periodEnd = profileData.last_period_end ? new Date(profileData.last_period_end) : new Date(periodStart);
        periodEnd.setDate(periodEnd.getDate() + (profileData.avg_period_duration || 5) - 1);
    }
    if (predictionData) {
        if (predictionData.ovulation_day) ovulationDay = new Date(predictionData.ovulation_day);
        if (predictionData.fertile_window_start && predictionData.fertile_window_end) {
            fertileStart = new Date(predictionData.fertile_window_start);
            fertileEnd = new Date(predictionData.fertile_window_end);
        }
    }
    calendarInstance = new FullCalendar.Calendar(el, {
        initialView: 'dayGridMonth',
        events: events,
        headerToolbar: { left: 'prev,next today', center: 'title', right: 'dayGridMonth,dayGridWeek' },
        dayCellClassNames: function(info) {
            const d = info.date;
            if (!periodStart || !predictionData || !predictionData.next_period) return [];
            const nextPeriod = new Date(predictionData.next_period);
            if (d < periodStart || d >= nextPeriod) return [];
            if (isBetween(d, periodStart, periodEnd)) return ['period-day'];
            if (fertileStart && fertileEnd && isBetween(d, fertileStart, fertileEnd)) return ['fertile-day'];
            if (ovulationDay && isSameDay(d, ovulationDay)) return ['ovulation-day'];
            return ['safe-day'];
        }
    });
    calendarInstance.render();
}

// ---- Auto Prompt ----
async function checkAutoPrompt() {
    try {
        const pred = await apiCall('/prediction');
        if (pred && pred.next_period) {
            const diff = Math.ceil((new Date(pred.next_period) - new Date()) / (1000*60*60*24));
            if (diff >= 0 && diff <= 2) {
                document.getElementById('modalMessage').textContent = `Your next period is predicted in ${diff} day(s).`;
                document.getElementById('autoPromptModal').style.display = 'flex';
            }
        }
    } catch(e) {}
}
document.getElementById('modalClose').addEventListener('click', ()=> document.getElementById('autoPromptModal').style.display='none');
document.getElementById('modalDismiss').addEventListener('click', ()=> document.getElementById('autoPromptModal').style.display='none');
document.getElementById('modalGoToLog').addEventListener('click', ()=>{
    document.getElementById('autoPromptModal').style.display='none';
    document.querySelector('.nav-item[data-page="log"]').click();
});

// ---- Male Dashboard ----
async function loadMaleDashboard() {
    try {
        const data = await apiCall('/user');
        const partner = data.partner_data;
        const container = document.getElementById('partnerData');
        if (partner) {
            const pred = partner.prediction;
            container.innerHTML = `
                <p><strong>Partner:</strong> ${partner.name}</p>
                <p><strong>Next Period:</strong> ${pred?.next_period || '--'}</p>
                <p><strong>Ovulation Day:</strong> ${pred?.ovulation_day || '--'}</p>
                <p><strong>Fertile Window:</strong> ${pred?.fertile_window_start || '--'} to ${pred?.fertile_window_end || '--'}</p>
                <p><strong>Cycle Day:</strong> ${pred?.cycle_day || '--'}</p>
                <hr><p><strong>💕 Intimacy Suggestion:</strong></p>
                <p>${getIntimacyTip(pred)}</p>
            `;
            const tipsContainer = document.getElementById('intimacyTips');
            if (tipsContainer) {
                tipsContainer.innerHTML = `
                    <p>${getIntimacyTip(pred)}</p>
                    <p style="margin-top:8px; font-size:13px; color:#B388D4;">
                        Based on her cycle day ${pred?.cycle_day || '--'}.
                    </p>
                `;
            }
        } else {
            container.innerHTML = '<p style="color:#B388D4;">No partner linked yet. Enter email above.</p>';
            const tipsContainer = document.getElementById('intimacyTips');
            if (tipsContainer) {
                tipsContainer.innerHTML = '<p style="color:#B388D4;">Link a partner to see intimacy suggestions.</p>';
            }
        }
        loadMessages(); // update badge
    } catch(e) { console.warn('Male dashboard error', e); }
}
function getIntimacyTip(pred) {
    if (!pred) return 'No cycle data.';
    const cd = pred.cycle_day || 0;
    if (cd >= 10 && cd <= 16) return '💕 Fertile window – best time to try for pregnancy.';
    if (cd >= 17 && cd <= 20) return '🌙 Luteal phase – she may be tired. Be supportive.';
    if (cd >= 21) return '🌸 Period coming soon – extra care and pampering.';
    return '🩸 Early cycle – good time for rest.';
}
document.getElementById('partnerForm')?.addEventListener('submit', async function(e) {
    e.preventDefault();
    const email = document.getElementById('partnerEmail').value.trim();
    if (!email) return showToast('Please enter an email.');
    try {
        await apiCall('/profile/update', 'POST', { partner_email: email });
        showToast('✅ Partner saved!');
        loadMaleDashboard();
    } catch(err) { showToast('❌ ' + err.message); }
});

// ---- Share with Partner ----
document.getElementById('sharePartnerForm')?.addEventListener('submit', async function(e) {
    e.preventDefault();
    const email = document.getElementById('sharePartnerEmail').value.trim();
    const message = document.getElementById('sharePartnerMessage').value.trim();
    if (!email) return showToast('Please enter partner email.');
    try {
        await apiCall('/share_with_partner', 'POST', { partner_email: email, message: message });
        showToast('✅ Cycle shared with partner! They will see it in Messages.');
        document.getElementById('sharePartnerEmail').value = '';
        document.getElementById('sharePartnerMessage').value = '';
        loadMessages(); // update badge
    } catch(err) { showToast('❌ ' + err.message); }
});

// ---- History ----
async function loadHistory() {
    try {
        const data = await apiCall('/cycles_with_symptoms');
        const container = document.getElementById('historyContainer');
        if (!data.cycles || data.cycles.length === 0) {
            container.innerHTML = '<p style="color:#B388D4; text-align:center; padding:30px 0;" data-i18n="no_history">No cycles logged yet.</p>';
            applyTranslations();
            return;
        }
        container.innerHTML = data.cycles.map(c => {
            const length = c.cycle_length || (c.end_date ? Math.round((new Date(c.end_date) - new Date(c.start_date)) / (1000*60*60*24)) + 1 : '--');
            return `<div class="history-cycle">
                <div class="cycle-header"><span>📅 ${c.start_date} → ${c.end_date || 'ongoing'}</span><span>Length: ${length} days</span></div>
                <div class="symptom-list">${c.symptoms && c.symptoms.length ? c.symptoms.map(s => `<span class="symptom-tag">${s.date} – Mood:${s.mood}, Flow:${s.flow}, Cramps:${s.cramps}</span>`).join('') : '<span style="color:#B388D4;">No symptoms.</span>'}</div>
            </div>`;
        }).join('');
    } catch(e) { console.warn('History error', e); }
}

// ---- Actions ----
async function loadActions() {
    try {
        const data = await apiCall('/actions');
        const container = document.getElementById('actionsContainer');
        container.innerHTML = '';
        for (let category of ['foods','exercises','remedies']) {
            const section = document.createElement('div');
            section.className = 'action-section';
            const titles = {'foods':'🍲 Foods to Eat','exercises':'🧘 Exercises','remedies':'💆 Remedies for Cramps'};
            section.innerHTML = `<h4>${titles[category]}</h4><ul>`;
            data[category].forEach(item => {
                section.innerHTML += `<li><i class="fas ${item.icon}" style="color:${item.color}; width:24px;"></i> ${item.name}</li>`;
            });
            section.innerHTML += `</ul>`;
            container.appendChild(section);
        }
    } catch(e) { console.warn('Actions error', e); }
}

// ---- Learn ----
async function loadLearn() {
    try {
        const data = await apiCall('/learn');
        const container = document.getElementById('learnContainer');
        if (!data.sections || data.sections.length === 0) {
            container.innerHTML = '<p style="color:#B388D4;">No educational content available.</p>';
            return;
        }
        container.innerHTML = data.sections.map(s => `
            <div class="learn-article"><h3>${s.title}</h3><p>${s.content}</p></div>
        `).join('');
    } catch(e) { console.warn('Learn error', e); }
}

// ---- Conceive ----
async function loadConceive() {
    if (!predictionData) {
        try { predictionData = await apiCall('/prediction'); } catch(e) {}
    }
    const fertileInfo = document.getElementById('conceiveFertilityInfo');
    const messageDiv = document.getElementById('conceiveMessage');
    if (predictionData && predictionData.cycle_day !== undefined) {
        const cycleDay = predictionData.cycle_day;
        if (cycleDay >= 8 && cycleDay <= 16) {
            fertileInfo.style.display = 'block';
            messageDiv.style.display = 'none';
            document.getElementById('conceiveDaysToOvulation').textContent =
                Math.ceil((new Date(predictionData.ovulation_day) - new Date()) / (1000*60*60*24)) || 'Today!';
            document.getElementById('conceiveDaysLeftFertile').textContent =
                Math.ceil((new Date(predictionData.fertile_window_end) - new Date()) / (1000*60*60*24)) || '0';
            document.getElementById('conceiveDailyTip').textContent =
                `Your fertile window is from ${predictionData.fertile_window_start} to ${predictionData.fertile_window_end}`;
            document.getElementById('conceiveFertileWindow').textContent =
                `${predictionData.fertile_window_start} – ${predictionData.fertile_window_end}`;
            document.getElementById('conceiveOvulation').textContent = predictionData.ovulation_day;
        } else {
            fertileInfo.style.display = 'none';
            messageDiv.style.display = 'block';
            let msg = '';
            if (cycleDay < 8) {
                msg = `Your fertile window will appear in ${8 - cycleDay} days. Start tracking your cycle.`;
            } else if (cycleDay > 16) {
                msg = `Your fertile window has passed. Your next period is predicted on ${predictionData.next_period}.`;
            } else {
                msg = 'Track your cycle to see your fertile window.';
            }
            messageDiv.innerHTML = `<p>${msg}</p>`;
        }
    } else {
        fertileInfo.style.display = 'none';
        messageDiv.style.display = 'block';
        messageDiv.innerHTML = `<p>Please log your period to get fertility predictions.</p>`;
    }
    applyTranslations();
}

// ---- Messages ----
async function loadMessages() {
    try {
        const data = await apiCall('/messages');
        const container = document.getElementById('messagesContainer');
        const badge = document.getElementById('msgBadge');
        if (!data.messages || data.messages.length === 0) {
            if (container) container.innerHTML = '<p style="color:#B388D4;">No messages yet.</p>';
            if (badge) badge.style.display = 'none';
            return;
        }
        const unread = data.messages.filter(m => !m.is_read).length;
        if (badge) {
            if (unread > 0) {
                badge.style.display = 'inline';
                badge.textContent = unread;
            } else {
                badge.style.display = 'none';
            }
        }
        if (container) {
            container.innerHTML = data.messages.map(m => `
                <div class="message-item" 
                     style="background:#1A0A1A; padding:12px 16px; border-radius:10px; margin-bottom:10px; border-left: 4px solid ${m.is_read ? '#4A1A6B' : '#D4AF37'}; cursor:pointer;"
                     onclick="markAsRead(${m.id})">
                    <div style="display:flex; justify-content:space-between; color:#B388D4; font-size:13px;">
                        <span><strong>${m.from_name || 'Unknown'}</strong></span>
                        <span>${new Date(m.created_at).toLocaleDateString()} ${new Date(m.created_at).toLocaleTimeString()}</span>
                        <button class="btn-sm btn-danger" style="padding:2px 8px; font-size:12px; background:transparent; border:none; color:#FF4444;" onclick="event.stopPropagation(); deleteMessage(${m.id})">
                            <i class="fas fa-trash"></i>
                        </button>
                    </div>
                    <div style="color:#D4B8E0; font-weight:600; margin:4px 0;">${m.subject}</div>
                    <div style="color:#D4B8E0; font-size:14px; white-space:pre-line;">${m.message}</div>
                    ${!m.is_read ? `<span style="color:#D4AF37; font-size:12px;">● New</span>` : ''}
                </div>
            `).join('');
        }
    } catch(e) {
        console.warn('Messages error', e);
        if (document.getElementById('messagesContainer')) {
            document.getElementById('messagesContainer').innerHTML = '<p style="color:#FF8A80;">Error loading messages.</p>';
        }
    }
}

async function deleteMessage(msgId) {
    if (!confirm('Delete this message?')) return;
    try {
        await apiCall(`/messages/${msgId}/delete`, 'POST');
        loadMessages();
    } catch(e) { showToast('❌ ' + e.message); }
}

async function markAsRead(msgId) {
    try {
        await apiCall(`/messages/${msgId}/read`, 'POST');
        loadMessages();
    } catch(e) { showToast('❌ ' + e.message); }
}

// ---- Log Handlers ----
document.getElementById('quickLogForm')?.addEventListener('submit', async function(e) {
    e.preventDefault();
    const start = document.getElementById('quickPeriodStart').value;
    const end = document.getElementById('quickPeriodEnd').value;
    if (!start) return showToast('Start date required');
    try {
        await apiCall('/cycles/add', 'POST', { start_date: start, end_date: end });
        showToast('✅ Period logged!');
        loadDashboard();
        loadHistory();
        loadCalendar();
    } catch(err) { showToast('❌ ' + err.message); }
});
document.getElementById('logPeriodForm')?.addEventListener('submit', async function(e) {
    e.preventDefault();
    const start = document.getElementById('logPeriodStart').value;
    const end = document.getElementById('logPeriodEnd').value;
    if (!start) return showToast('Start date required');
    try {
        await apiCall('/cycles/add', 'POST', { start_date: start, end_date: end });
        showToast('✅ Period logged!');
        loadHistory();
        loadCalendar();
    } catch(err) { showToast('❌ ' + err.message); }
});
document.getElementById('symptomForm')?.addEventListener('submit', async function(e) {
    e.preventDefault();
    const date = document.getElementById('symptomDate').value;
    const mood = document.getElementById('symptomMood').value;
    const flow = document.getElementById('symptomFlow').value;
    const cramps = document.getElementById('symptomCramps').value;
    const headache = document.getElementById('symptomHeadache').value;
    const bloating = document.getElementById('symptomBloating').value;
    const fatigue = document.getElementById('symptomFatigue').value;
    const notes = document.getElementById('symptomNotes').value;
    if (!date) return showToast('Date required');
    try {
        await apiCall('/symptoms/add', 'POST', { date, mood, flow, cramps, headache, bloating, fatigue, notes });
        showToast('✅ Symptoms logged!');
        loadCharts();
        loadHistory();
    } catch(err) { showToast('❌ ' + err.message); }
});

// ---- Init ----
document.addEventListener('DOMContentLoaded', function() {
    const today = new Date().toISOString().split('T')[0];
    document.querySelectorAll('input[type="date"]').forEach(el => { if (!el.value) el.value = today; });
    if (document.querySelector('.female-dashboard')) loadDashboard();
    else if (document.querySelector('.male-dashboard')) loadMaleDashboard();
    loadHistory();
    loadActions();
    loadLearn();
    loadConceive();
    loadMessages(); // load messages on page load to update badge
});

console.log('💜 CycleCare fully loaded with messages');