// ================================================================
//  CycleCare – Complete Frontend Logic
//  Navigation, Pages, Calendar, Auto-Prompt, Conceive Page
// ================================================================

const API_BASE = '/api';
let calendarInstance = null;
let allCycles = [];
let predictionData = null;
let profileData = null;

// --- Toast ---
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

// --- API ---
async function apiCall(endpoint, method = 'GET', body = null) {
    const opts = { method, headers: { 'Content-Type': 'application/json' } };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(API_BASE + endpoint, opts);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'API error');
    return data;
}

// ================================================================
//  HELPER – Compare dates as YYYY-MM-DD (local time)
// ================================================================
function toDateStr(date) {
    const d = new Date(date);
    return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
}
function isSameDay(d1, d2) {
    return toDateStr(d1) === toDateStr(d2);
}
function isBetween(date, start, end) {
    const d = toDateStr(date);
    return d >= toDateStr(start) && d <= toDateStr(end);
}

// ================================================================
//  NAVIGATION (with page‑specific loads)
// ================================================================
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', function() {
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        this.classList.add('active');
        const page = this.dataset.page;
        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
        document.getElementById('page-' + page).classList.add('active');

        // Load data for the page
        if (page === 'history') loadHistory();
        if (page === 'actions') loadActions();
        if (page === 'learn') loadLearn();
        if (page === 'conceive') loadConceive();
        if (page === 'dashboard') loadDashboard();
    });
});

// ================================================================
//  DASHBOARD
// ================================================================
async function loadDashboard() {
    try {
        // Load user profile and prediction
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
            // Progress
            const total = 28;
            const day = pred.cycle_day || 0;
            const pct = Math.min((day / total) * 100, 100);
            document.getElementById('cycleProgressFill').style.width = pct + '%';
            document.getElementById('dashCycleDayProgress').textContent = day;
            document.getElementById('dashTotalDays').textContent = total;
        }
        // Check for auto-prompt
        await checkAutoPrompt();
        // Reload calendar with fresh data
        await loadCalendar();
    } catch (e) { console.warn('Dashboard load error', e); }
}

// ================================================================
//  AUTO-PROMPT
// ================================================================
async function checkAutoPrompt() {
    try {
        const pred = await apiCall('/prediction');
        if (pred && pred.next_period) {
            const nextPeriod = new Date(pred.next_period);
            const today = new Date();
            const diffDays = Math.ceil((nextPeriod - today) / (1000 * 60 * 60 * 24));
            if (diffDays >= 0 && diffDays <= 2) {
                document.getElementById('modalMessage').textContent =
                    `Your next period is predicted in ${diffDays} day(s). Please log your symptoms to help us track your cycle better.`;
                document.getElementById('autoPromptModal').style.display = 'flex';
            }
        }
    } catch (e) { console.warn('Auto-prompt check failed'); }
}

document.getElementById('modalClose').addEventListener('click', function() {
    document.getElementById('autoPromptModal').style.display = 'none';
});
document.getElementById('modalDismiss').addEventListener('click', function() {
    document.getElementById('autoPromptModal').style.display = 'none';
});
document.getElementById('modalGoToLog').addEventListener('click', function() {
    document.getElementById('autoPromptModal').style.display = 'none';
    document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
    document.querySelector('.nav-item[data-page="log"]').classList.add('active');
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.getElementById('page-log').classList.add('active');
});

// ================================================================
//  QUICK LOG (Dashboard)
// ================================================================
document.getElementById('quickLogForm').addEventListener('submit', async function(e) {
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
    } catch (err) { showToast('❌ ' + err.message); }
});

// ================================================================
//  LOG PERIOD & SYMPTOMS
// ================================================================
document.getElementById('logPeriodForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    const start = document.getElementById('logPeriodStart').value;
    const end = document.getElementById('logPeriodEnd').value;
    if (!start) return showToast('Start date required');
    try {
        await apiCall('/cycles/add', 'POST', { start_date: start, end_date: end });
        showToast('✅ Period logged!');
        loadHistory();
        loadCalendar();
    } catch (err) { showToast('❌ ' + err.message); }
});

document.getElementById('symptomForm').addEventListener('submit', async function(e) {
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
        await apiCall('/symptoms/add', 'POST', {
            date, mood, flow, cramps, headache, bloating, fatigue, notes
        });
        showToast('✅ Symptoms logged!');
        loadHistory();
    } catch (err) { showToast('❌ ' + err.message); }
});

// ================================================================
//  HISTORY
// ================================================================
async function loadHistory() {
    try {
        const data = await apiCall('/cycles_with_symptoms');
        allCycles = data.cycles || [];
        const container = document.getElementById('historyContainer');
        if (!allCycles.length) {
            container.innerHTML = '<p style="color:#B388D4; text-align:center; padding:30px 0;">No cycles logged yet. Start tracking your period!</p>';
            return;
        }
        container.innerHTML = allCycles.map(c => `
            <div class="history-cycle">
                <div class="cycle-header">
                    <span>📅 ${c.start_date} → ${c.end_date || 'ongoing'}</span>
                    <span>Length: ${c.cycle_length || '--'} days</span>
                </div>
                <div class="symptom-list">
                    ${c.symptoms && c.symptoms.length ? c.symptoms.map(s => `
                        <span class="symptom-tag">
                            ${s.date} – Mood: ${s.mood}, Flow: ${s.flow}, Cramps: ${s.cramps}
                            ${s.notes ? '📝' : ''}
                        </span>
                    `).join('') : '<span style="color:#B388D4; font-size:13px;">No symptoms logged for this cycle.</span>'}
                </div>
            </div>
        `).join('');
    } catch (e) { console.warn('History load error', e); }
}

// ================================================================
//  ACTIONS (with icons)
// ================================================================
async function loadActions() {
    try {
        const data = await apiCall('/actions');
        const container = document.getElementById('actionsContainer');
        container.innerHTML = '';

        const foodSection = document.createElement('div');
        foodSection.className = 'action-section';
        foodSection.innerHTML = `<h4>🍲 Foods to Eat</h4><ul>`;
        data.foods.forEach(item => {
            foodSection.innerHTML += `<li><i class="fas ${item.icon}" style="color:${item.color}; width:24px;"></i> ${item.name}</li>`;
        });
        foodSection.innerHTML += `</ul>`;
        container.appendChild(foodSection);

        const exerciseSection = document.createElement('div');
        exerciseSection.className = 'action-section';
        exerciseSection.innerHTML = `<h4>🧘 Exercises</h4><ul>`;
        data.exercises.forEach(item => {
            exerciseSection.innerHTML += `<li><i class="fas ${item.icon}" style="color:${item.color}; width:24px;"></i> ${item.name}</li>`;
        });
        exerciseSection.innerHTML += `</ul>`;
        container.appendChild(exerciseSection);

        const remedySection = document.createElement('div');
        remedySection.className = 'action-section';
        remedySection.innerHTML = `<h4>💆 Remedies for Cramps</h4><ul>`;
        data.remedies.forEach(item => {
            remedySection.innerHTML += `<li><i class="fas ${item.icon}" style="color:${item.color}; width:24px;"></i> ${item.name}</li>`;
        });
        remedySection.innerHTML += `</ul>`;
        container.appendChild(remedySection);
    } catch (e) {
        console.warn('Actions load error', e);
    }
}

// ================================================================
//  LEARN
// ================================================================
async function loadLearn() {
    try {
        const data = await apiCall('/learn');
        const container = document.getElementById('learnContainer');
        container.innerHTML = data.sections.map(s => `
            <div class="learn-article">
                <h3>${s.title}</h3>
                <p>${s.content}</p>
            </div>
        `).join('');
    } catch (e) { console.warn('Learn load error', e); }
}

// ================================================================
//  CONCEIVE PAGE – Load fertility data
// ================================================================
function loadConceive() {
    // If predictionData is not already loaded, fetch it
    if (!predictionData) {
        apiCall('/prediction')
            .then(pred => {
                predictionData = pred;
                updateConceiveUI(pred);
            })
            .catch(() => {
                document.getElementById('conceiveDaysToOvulation').textContent = '--';
                document.getElementById('conceiveDaysLeftFertile').textContent = '--';
                document.getElementById('conceiveDailyTip').textContent = 'Please log your period to get predictions.';
            });
    } else {
        updateConceiveUI(predictionData);
    }
}

function updateConceiveUI(pred) {
    if (!pred) {
        document.getElementById('conceiveDaysToOvulation').textContent = '--';
        document.getElementById('conceiveDaysLeftFertile').textContent = '--';
        document.getElementById('conceiveDailyTip').textContent = 'No cycle data yet. Log your period to get predictions.';
        document.getElementById('conceiveFertileWindow').textContent = '--';
        document.getElementById('conceiveOvulation').textContent = '--';
        return;
    }

    // ---- Days until ovulation ----
    const today = new Date();
    const ovulationDay = new Date(pred.ovulation_day);
    const daysUntilOvulation = Math.ceil((ovulationDay - today) / (1000 * 60 * 60 * 24));
    document.getElementById('conceiveDaysToOvulation').textContent = daysUntilOvulation > 0 ? daysUntilOvulation : 'Today!';

    // ---- Days left in fertile window ----
    const fertileEnd = new Date(pred.fertile_window_end);
    const daysLeft = Math.ceil((fertileEnd - today) / (1000 * 60 * 60 * 24));
    document.getElementById('conceiveDaysLeftFertile').textContent = daysLeft > 0 ? daysLeft : '0';

    // ---- Daily tip (based on cycle day) ----
    const cycleDay = pred.cycle_day || 0;
    let tip = '';
    if (cycleDay <= 5) {
        tip = '🩸 Your period has started. Rest and hydrate.';
    } else if (cycleDay <= 10) {
        tip = '🌱 You are in the follicular phase. Your fertile window is approaching.';
    } else if (cycleDay <= 13) {
        tip = '💕 Your fertile window is near. Start tracking cervical mucus.';
    } else if (cycleDay === 14) {
        tip = '🥚 Today is ovulation day – your most fertile day!';
    } else if (cycleDay <= 20) {
        tip = '🌙 Ovulation has passed. You are in the luteal phase.';
    } else {
        tip = '🌸 Your next period is coming soon. Take care of yourself.';
    }
    document.getElementById('conceiveDailyTip').textContent = tip;

    // ---- Fertile window & ovulation day ----
    const fw = pred.fertile_window_start && pred.fertile_window_end ?
        `${pred.fertile_window_start} – ${pred.fertile_window_end}` : '--';
    document.getElementById('conceiveFertileWindow').textContent = fw;
    document.getElementById('conceiveOvulation').textContent = pred.ovulation_day || '--';
}

// ================================================================
//  CALENDAR (with day colors)
// ================================================================
async function loadCalendar() {
    if (calendarInstance) {
        calendarInstance.destroy();
    }
    const calendarEl = document.getElementById('calendar');

    // Fetch cycles to get events
    const cycles = await apiCall('/cycles');
    const events = cycles.cycles.map(c => ({
        title: '🩸 Period',
        start: c.start_date,
        end: c.end_date ? new Date(new Date(c.end_date).getTime() + 86400000) : null,
        color: '#FF4444',
        allDay: true
    }));

    // Add ovulation and fertile window events
    try {
        const pred = await apiCall('/prediction');
        if (pred && pred.ovulation_day) {
            events.push({
                title: '🥚 Ovulation',
                start: pred.ovulation_day,
                color: '#D4AF37',
                allDay: true
            });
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

    // Ensure profile and prediction data are loaded
    if (!profileData) {
        try {
            const userData = await apiCall('/user');
            profileData = userData.profile;
        } catch (e) {}
    }
    if (!predictionData) {
        try {
            predictionData = await apiCall('/prediction');
        } catch (e) {}
    }

    // Prepare cycle date ranges using local dates
    let periodStart = null, periodEnd = null, ovulationDay = null, fertileStart = null, fertileEnd = null;
    if (profileData && profileData.last_period_start) {
        periodStart = new Date(profileData.last_period_start);
        if (profileData.last_period_end) {
            periodEnd = new Date(profileData.last_period_end);
        } else {
            const duration = profileData.avg_period_duration || 5;
            periodEnd = new Date(periodStart);
            periodEnd.setDate(periodEnd.getDate() + duration - 1);
        }
    }
    if (predictionData) {
        if (predictionData.ovulation_day) {
            ovulationDay = new Date(predictionData.ovulation_day);
        }
        if (predictionData.fertile_window_start && predictionData.fertile_window_end) {
            fertileStart = new Date(predictionData.fertile_window_start);
            fertileEnd = new Date(predictionData.fertile_window_end);
        }
    }

    // Calendar initialization
    calendarInstance = new FullCalendar.Calendar(calendarEl, {
        initialView: 'dayGridMonth',
        events: events,
        headerToolbar: {
            left: 'prev,next today',
            center: 'title',
            right: 'dayGridMonth,dayGridWeek'
        },
        eventDidMount: function(info) {
            info.el.title = info.event.title;
        },
        dayCellClassNames: function(info) {
            const date = info.date;
            if (!periodStart || !predictionData) return [];
            const nextPeriod = new Date(predictionData.next_period);
            if (date < periodStart || date >= nextPeriod) return [];

            if (isBetween(date, periodStart, periodEnd)) {
                return ['period-day'];
            }
            if (fertileStart && fertileEnd && isBetween(date, fertileStart, fertileEnd)) {
                return ['fertile-day'];
            }
            if (ovulationDay && isSameDay(date, ovulationDay)) {
                return ['ovulation-day'];
            }
            return ['safe-day'];
        }
    });
    calendarInstance.render();
}

// ================================================================
//  INIT
// ================================================================
document.addEventListener('DOMContentLoaded', function() {
    const today = new Date().toISOString().split('T')[0];
    document.querySelectorAll('input[type="date"]').forEach(el => {
        if (!el.value) el.value = today;
    });
    loadDashboard();
    loadActions();
    loadLearn();
    loadHistory();
    loadConceive(); // Load conceive page data on first load
});

console.log('💜 CycleCare fully loaded with conceive page!');