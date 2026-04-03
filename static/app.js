// Study Planner - Frontend Application

const API_BASE = '/api';
let token = localStorage.getItem('token');
let currentUser = null;

// ============== Theme Functions ==============

function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeIcon(savedTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    updateThemeIcon(newTheme);
}

function updateThemeIcon(theme) {
    const themeIcon = document.getElementById('themeIcon');
    if (themeIcon) {
        themeIcon.textContent = theme === 'dark' ? '☀️' : '🌙';
    }
}

// ============== API Helpers ==============

async function apiCall(endpoint, options = {}) {
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };
    
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }
    
    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers
    });
    
    if (response.status === 401) {
        logout();
        throw new Error('Session expired');
    }
    
    if (!response.ok) {
        let errorMsg = 'API Error';
        try {
            const error = await response.json();
            errorMsg = error.detail || error.message || errorMsg;
        } catch (e) {
            // Not JSON, probably an unhandled internal error like a database connection failure
            errorMsg = await response.text() || `Server error (${response.status})`;
        }
        throw new Error(errorMsg);
    }
    
    return response.json();
}

// ============== Auth Functions ==============

async function login(email, password) {
    const data = await apiCall('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password })
    });
    
    token = data.access_token;
    localStorage.setItem('token', token);
    await loadUser();
    showDashboard();
}

async function register(email, password, name) {
    await apiCall('/auth/register', {
        method: 'POST',
        body: JSON.stringify({ email, password, name })
    });
    
    // Auto login after register
    await login(email, password);
}

async function loadUser() {
    try {
        currentUser = await apiCall('/auth/me');
        document.getElementById('userName').textContent = currentUser.name;
        document.getElementById('logoutBtn').style.display = 'block';
        document.getElementById('notificationBell').style.display = 'block';
    } catch (e) {
        console.error('Failed to load user:', e);
    }
}

function logout() {
    token = null;
    currentUser = null;
    localStorage.removeItem('token');
    showAuth();
}

function showAuth() {
    document.getElementById('authSection').style.display = 'flex';
    document.getElementById('dashboard').style.display = 'none';
    document.getElementById('logoutBtn').style.display = 'none';
    document.getElementById('notificationBell').style.display = 'none';
    document.getElementById('userName').textContent = 'Guest';
    
    // Stop notification polling
    if (notificationPollingInterval) {
        clearInterval(notificationPollingInterval);
        notificationPollingInterval = null;
    }
}

function showDashboard() {
    document.getElementById('authSection').style.display = 'none';
    document.getElementById('dashboard').style.display = 'block';
    loadDashboardData();
}

// ============== Data Loading ==============

async function loadDashboardData() {
    await Promise.all([
        loadMetrics(),
        loadSubjects(),
        loadCurrentSchedule(),
        loadReminders(),
        loadNotifications(),
        loadAnalytics()
    ]);
    
    // Request browser notification permission
    requestNotificationPermission();
    
    // Start polling for new notifications
    startNotificationPolling();
}

async function loadMetrics() {
    try {
        const data = await apiCall('/metrics/summary');
        
        document.getElementById('complianceRate').textContent = 
            Math.round(data.this_week.compliance_rate * 100) + '%';
        document.getElementById('hoursStudied').textContent = 
            data.this_week.hours_studied.toFixed(1);
        document.getElementById('streakDays').textContent = data.streak_days;
        document.getElementById('upcomingSessions').textContent = data.upcoming_24h;
    } catch (e) {
        console.error('Failed to load metrics:', e);
    }
}

async function loadSubjects() {
    try {
        const subjects = await apiCall('/subjects');
        const container = document.getElementById('subjectsList');
        
        if (subjects.length === 0) {
            container.innerHTML = '<p class="empty-state">No subjects yet</p>';
            return;
        }
        
        container.innerHTML = subjects.map(s => `
            <div class="subject-item">
                <div class="subject-color" style="background: ${s.color || '#6366f1'}"></div>
                <span class="subject-name">${s.name}</span>
                <span class="subject-priority priority-${s.priority}">${s.priority}</span>
            </div>
        `).join('');
    } catch (e) {
        console.error('Failed to load subjects:', e);
    }
}

async function loadCurrentSchedule() {
    try {
        const schedule = await apiCall('/schedules/current');
        const container = document.getElementById('scheduleContainer');
        
        if (!schedule || schedule.sessions.length === 0) {
            container.innerHTML = '<p class="empty-state">No schedule yet. Generate one to get started!</p>';
            return;
        }
        
        // Group sessions by date
        const byDate = {};
        schedule.sessions.forEach(s => {
            const date = new Date(s.start_time).toLocaleDateString('en-US', { 
                weekday: 'short', month: 'short', day: 'numeric' 
            });
            if (!byDate[date]) byDate[date] = [];
            byDate[date].push(s);
        });
        
        let html = '';
        for (const [date, sessions] of Object.entries(byDate)) {
            html += `<h4 style="margin: 16px 0 8px; color: var(--text-secondary);">${date}</h4>`;
            sessions.forEach(s => {
                const startTime = new Date(s.start_time).toLocaleTimeString('en-US', { 
                    hour: '2-digit', minute: '2-digit' 
                });
                const endTime = new Date(s.end_time).toLocaleTimeString('en-US', { 
                    hour: '2-digit', minute: '2-digit' 
                });
                
                html += `
                    <div class="session-card" data-id="${s.id}">
                        <div class="session-time">${startTime} - ${endTime}</div>
                        <div class="session-info">
                            <div class="session-subject">${s.subject_name}</div>
                            <div class="session-duration">${s.duration_hours.toFixed(1)}h</div>
                        </div>
                        <span class="session-status status-${s.status}">${s.status}</span>
                        ${s.status === 'scheduled' ? `
                            <div class="session-actions">
                                <button class="btn btn-sm" onclick="completeSession('${s.id}')">Complete</button>
                                <button class="btn btn-sm" onclick="missSession('${s.id}')">Missed</button>
                            </div>
                        ` : ''}
                    </div>
                `;
            });
        }
        
        container.innerHTML = html;
    } catch (e) {
        console.error('Failed to load schedule:', e);
    }
}

async function loadReminders() {
    try {
        const reminders = await apiCall('/reminders/upcoming?hours=48');
        const container = document.getElementById('remindersList');
        
        if (reminders.length === 0) {
            container.innerHTML = '<p class="empty-state">No reminders</p>';
            return;
        }
        
        container.innerHTML = reminders.slice(0, 5).map(r => {
            const time = new Date(r.scheduled_for).toLocaleString('en-US', {
                weekday: 'short', hour: '2-digit', minute: '2-digit'
            });
            return `
                <div class="reminder-item">
                    <div class="reminder-title">${r.title}</div>
                    <div class="reminder-time">${time}</div>
                </div>
            `;
        }).join('');
    } catch (e) {
        console.error('Failed to load reminders:', e);
    }
}

// ============== Notification Functions ==============

let notificationPollingInterval = null;
let lastNotificationCheck = null;

async function loadNotifications() {
    try {
        const data = await apiCall('/notifications?unread_only=true&limit=10');
        
        // Update notification badge if exists
        const badge = document.getElementById('notificationBadge');
        if (badge) {
            if (data.unread_count > 0) {
                badge.textContent = data.unread_count;
                badge.style.display = 'inline-block';
            } else {
                badge.style.display = 'none';
            }
        }
        
        // Show browser notifications for new items
        if (lastNotificationCheck && data.notifications.length > 0) {
            const newNotifications = data.notifications.filter(n => 
                new Date(n.created_at) > lastNotificationCheck
            );
            
            newNotifications.forEach(notif => {
                showBrowserNotification(notif.title, notif.message);
            });
        }
        
        lastNotificationCheck = new Date();
    } catch (e) {
        console.error('Failed to load notifications:', e);
    }
}

function requestNotificationPermission() {
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission().then(permission => {
            if (permission === 'granted') {
                console.log('Browser notifications enabled');
            }
        });
    }
}

function showBrowserNotification(title, message) {
    if ('Notification' in window && Notification.permission === 'granted') {
        const notification = new Notification(title, {
            body: message,
            icon: '/static/favicon.ico',
            badge: '/static/favicon.ico',
            tag: 'study-planner-reminder',
            requireInteraction: false
        });
        
        notification.onclick = () => {
            window.focus();
            notification.close();
        };
        
        // Auto-close after 5 seconds
        setTimeout(() => notification.close(), 5000);
    }
}

function startNotificationPolling() {
    // Poll for new notifications every 30 seconds
    if (notificationPollingInterval) {
        clearInterval(notificationPollingInterval);
    }
    
    notificationPollingInterval = setInterval(() => {
        loadNotifications();
    }, 30000); // 30 seconds
}

async function markNotificationRead(notificationId) {
    try {
        await apiCall(`/notifications/${notificationId}/read`, { method: 'POST' });
        await loadNotifications();
    } catch (e) {
        console.error('Failed to mark notification as read:', e);
    }
}

async function markAllNotificationsRead() {
    try {
        await apiCall('/notifications/read-all', { method: 'POST' });
        await loadNotifications();
    } catch (e) {
        console.error('Failed to mark all notifications as read:', e);
    }
}

// ============== Analytics Functions ==============

async function loadAnalytics() {
    try {
        // Load all analytics data in parallel
        const [summary, trends] = await Promise.all([
            apiCall('/analytics/summary'),
            apiCall('/analytics/trends?days=7')
        ]);
        
        // Update overall readiness
        const readinessEl = document.getElementById('overallReadiness');
        if (readinessEl) {
            readinessEl.textContent = Math.round(summary.readiness.overall) + '%';
        }
        
        // Render readiness bars
        await renderReadinessBars();
        
        // Render weak areas
        await renderWeakAreas();
        
        // Render recommendations
        renderRecommendations(summary.recommendations, summary.today_focus);
        
        // Render trend chart
        renderTrendChart(trends);
        
    } catch (e) {
        console.error('Failed to load analytics:', e);
    }
}

async function renderReadinessBars() {
    try {
        const data = await apiCall('/analytics/readiness');
        const container = document.getElementById('readinessBars');
        
        if (!data.subjects || data.subjects.length === 0) {
            container.innerHTML = '<p class="empty-state">Add subjects to see readiness</p>';
            return;
        }
        
        container.innerHTML = data.subjects.slice(0, 4).map(s => {
            const level = s.readiness_level.replace('_', '-');
            const daysText = s.days_until_exam !== null ? `${s.days_until_exam}d` : '';
            
            return `
                <div class="readiness-item">
                    <div class="readiness-item-header">
                        <span class="readiness-subject">${s.subject_name}</span>
                        <span class="readiness-percent">${Math.round(s.readiness_score)}% ${daysText}</span>
                    </div>
                    <div class="readiness-bar">
                        <div class="readiness-bar-fill ${level}" style="width: ${Math.min(s.readiness_score, 100)}%"></div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (e) {
        console.error('Failed to render readiness bars:', e);
    }
}

async function renderWeakAreas() {
    try {
        const data = await apiCall('/analytics/weak-areas');
        const container = document.getElementById('weakAreasList');
        
        if (!data.weak_areas || data.weak_areas.length === 0) {
            container.innerHTML = '<p class="empty-state">All subjects looking good! 🎉</p>';
            return;
        }
        
        container.innerHTML = data.weak_areas.slice(0, 3).map(area => {
            const icon = area.severity >= 4 ? '🔴' : area.severity >= 2 ? '🟡' : '🟢';
            const issue = area.issues[0] || 'Needs attention';
            
            return `
                <div class="weak-area-item">
                    <span class="weak-area-icon">${icon}</span>
                    <div class="weak-area-content">
                        <div class="weak-area-subject">${area.subject_name}</div>
                        <div class="weak-area-issue">${issue}</div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (e) {
        console.error('Failed to render weak areas:', e);
    }
}

function renderRecommendations(recommendations, todayFocus) {
    const container = document.getElementById('recommendationsList');
    
    if ((!recommendations || recommendations.length === 0) && (!todayFocus || todayFocus.length === 0)) {
        container.innerHTML = '<p class="empty-state">Check back later for recommendations</p>';
        return;
    }
    
    let html = '';
    
    // Today's focus subjects
    if (todayFocus && todayFocus.length > 0) {
        html += `
            <div class="recommendation-item">
                <span class="recommendation-priority high"></span>
                <span class="recommendation-text">Focus today: <strong>${todayFocus.join(', ')}</strong></span>
            </div>
        `;
    }
    
    // Other recommendations
    if (recommendations) {
        html += recommendations.slice(0, 2).map(rec => {
            const priorityClass = rec.priority || 'medium';
            return `
                <div class="recommendation-item">
                    <span class="recommendation-priority ${priorityClass}"></span>
                    <span class="recommendation-text">${rec.action}</span>
                </div>
            `;
        }).join('');
    }
    
    container.innerHTML = html;
}

function renderTrendChart(data) {
    const container = document.getElementById('trendChart');
    const trendIndicator = document.getElementById('trendIndicator');
    const weeklyHoursEl = document.getElementById('weeklyHoursTotal');
    const completionRateEl = document.getElementById('completionRateStat');
    
    if (!data.daily_data || data.daily_data.length === 0) {
        container.innerHTML = '<p class="empty-state">No study data yet</p>';
        return;
    }
    
    // Find max hours for scaling
    const maxHours = Math.max(...data.daily_data.map(d => d.hours_studied), 1);
    const today = new Date().toISOString().split('T')[0];
    
    // Render bars
    container.innerHTML = data.daily_data.map(d => {
        const height = (d.hours_studied / maxHours) * 100;
        const isToday = d.date === today;
        const dayName = new Date(d.date).toLocaleDateString('en-US', { weekday: 'short' });
        
        return `
            <div class="trend-bar ${isToday ? 'today' : ''}" 
                 style="height: ${Math.max(height, 5)}%"
                 title="${dayName}: ${d.hours_studied.toFixed(1)}h"></div>
        `;
    }).join('');
    
    // Update trend indicator
    if (trendIndicator) {
        trendIndicator.textContent = data.trend === 'improving' ? '📈 Improving' : 
                                     data.trend === 'declining' ? '📉 Declining' : '➡️ Stable';
        trendIndicator.className = `trend-indicator ${data.trend}`;
    }
    
    // Update summary stats
    if (weeklyHoursEl && data.summary) {
        weeklyHoursEl.textContent = data.summary.total_hours.toFixed(1) + 'h';
    }
    if (completionRateEl && data.summary) {
        completionRateEl.textContent = Math.round(data.summary.completion_rate) + '%';
    }
}

// ============== Actions ==============

async function completeSession(sessionId) {
    try {
        await apiCall(`/sessions/${sessionId}/complete`, { method: 'POST' });
        await loadDashboardData();
    } catch (e) {
        alert('Failed to complete session: ' + e.message);
    }
}

async function missSession(sessionId) {
    try {
        await apiCall(`/sessions/${sessionId}/missed`, { method: 'POST' });
        await loadDashboardData();
    } catch (e) {
        alert('Failed to mark session as missed: ' + e.message);
    }
}

async function generateSchedule(formData) {
    const btn = document.querySelector('#scheduleForm button');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Generating...';
    
    try {
        const result = await apiCall('/schedules/generate', {
            method: 'POST',
            body: JSON.stringify({
                start_date: new Date(formData.startDate).toISOString(),
                end_date: new Date(formData.endDate).toISOString(),
                preferred_hours_per_day: parseFloat(formData.hoursPerDay),
                preferred_start_hour: parseInt(formData.startHour),
                preferred_end_hour: parseInt(formData.endHour)
            })
        });
        
        closeModal('scheduleModal');
        await loadDashboardData();
        
        // Show AI reasoning
        if (result.agent_reasoning) {
            addChatMessage('assistant', result.agent_reasoning);
        }
    } catch (e) {
        alert('Failed to generate schedule: ' + e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Generate with AI';
    }
}

async function addSubject(formData) {
    try {
        const payload = {
            name: formData.name,
            priority: formData.priority,
            weekly_hours_goal: parseFloat(formData.weeklyHours)
        };
        
        if (formData.examDate) {
            payload.exam_date = new Date(formData.examDate).toISOString();
        }
        
        await apiCall('/subjects', {
            method: 'POST',
            body: JSON.stringify(payload)
        });
        
        closeModal('subjectModal');
        await loadSubjects();
    } catch (e) {
        alert('Failed to add subject: ' + e.message);
    }
}

async function generateReminders() {
    const btn = document.getElementById('generateRemindersBtn');
    btn.disabled = true;
    btn.textContent = 'Generating...';
    
    try {
        const result = await apiCall('/reminders/generate', { method: 'POST' });
        await loadReminders();
        
        if (result.agent_response) {
            addChatMessage('assistant', result.agent_response);
        }
    } catch (e) {
        alert('Failed to generate reminders: ' + e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Generate';
    }
}

async function sendChat(message) {
    addChatMessage('user', message);
    
    // Add loading indicator
    const loadingId = addLoadingMessage();
    
    try {
        const result = await apiCall('/chat', {
            method: 'POST',
            body: JSON.stringify({ message })  // Agent is auto-detected
        });
        
        // Remove loading indicator
        removeLoadingMessage(loadingId);
        
        // Pass the agent type to show the correct avatar
        addChatMessage('assistant', result.response, result.agent);
    } catch (e) {
        removeLoadingMessage(loadingId);
        addChatMessage('assistant', 'Sorry, I encountered an error: ' + e.message, 'tutor');
    }
}

function addLoadingMessage() {
    const container = document.getElementById('chatMessages');
    const loadingId = 'loading-' + Date.now();
    
    const loadingHtml = `
        <div class="chat-message assistant loading-message" id="${loadingId}">
            <div class="chat-avatar thinking">
                <div class="thinking-dots">
                    <span></span><span></span><span></span>
                </div>
            </div>
            <div class="chat-message-content">
                <span class="agent-label">Thinking...</span>
                <p class="typing-indicator">Processing your request<span class="dots"></span></p>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', loadingHtml);
    container.scrollTop = container.scrollHeight;
    
    return loadingId;
}

function removeLoadingMessage(loadingId) {
    const loadingEl = document.getElementById(loadingId);
    if (loadingEl) {
        loadingEl.remove();
    }
}

function toggleChatExpand() {
    const dashboard = document.getElementById('dashboard');
    const chatInput = document.getElementById('chatInput');
    
    dashboard.classList.toggle('chat-expanded');
    
    // Focus the chat input when expanded
    if (dashboard.classList.contains('chat-expanded')) {
        chatInput.focus();
    }
}

async function clearChatHistory() {
    try {
        // Clear server-side history
        await apiCall('/chat/history', { method: 'DELETE' });
        
        // Clear the chat UI
        const container = document.getElementById('chatMessages');
        container.innerHTML = `
            <div class="chat-message assistant">
                <div class="chat-avatar tutor">📚</div>
                <div class="chat-message-content">
                    <span class="agent-label">Study Assistant</span>
                    <p>Chat cleared! How can I help you?</p>
                </div>
            </div>
        `;
    } catch (e) {
        console.error('Failed to clear chat history:', e);
    }
}

function addChatMessage(role, content, agentType = null) {
    const container = document.getElementById('chatMessages');
    const div = document.createElement('div');
    div.className = `chat-message ${role}`;
    
    // Render markdown if available, otherwise fallback to plain text
    let renderedContent;
    if (typeof marked !== 'undefined') {
        // Use marked.js to render markdown
        renderedContent = marked.parse(content, {
            breaks: true, // Convert line breaks to <br>
            gfm: true,   // GitHub Flavored Markdown
        });
    } else {
        // Fallback: escape HTML and convert newlines to <br>
        const escaped = content
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
        renderedContent = escaped.replace(/\n/g, '<br>');
    }
    
    // Define agent avatars and labels
    const agentInfo = {
        scheduler: { icon: '📅', label: 'Scheduler' },
        reminder: { icon: '🔔', label: 'Reminder' },
        tutor: { icon: '📚', label: 'Tutor' }
    };
    
    if (role === 'user') {
        div.innerHTML = `
            <div class="chat-avatar">👤</div>
            <div class="chat-message-content">${renderedContent}</div>
        `;
    } else {
        const agent = agentType || 'tutor';
        const info = agentInfo[agent] || agentInfo.tutor;
        
        div.innerHTML = `
            <div class="chat-avatar ${agent}">${info.icon}</div>
            <div class="chat-message-content">
                <span class="agent-label">${info.label} Agent</span>
                ${renderedContent}
            </div>
        `;
    }
    
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

// ============== Modal Functions ==============

function openModal(modalId) {
    document.getElementById(modalId).style.display = 'flex';
}

function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// ============== Event Listeners ==============

document.addEventListener('DOMContentLoaded', () => {
    // Initialize theme
    initTheme();
    
    // Theme toggle
    document.getElementById('themeToggle').addEventListener('click', toggleTheme);
    
    // Check if logged in
    if (token) {
        loadUser().then(showDashboard).catch(showAuth);
    } else {
        showAuth();
    }
    
    // Auth form
    let isLogin = true;
    
    document.getElementById('authToggle').addEventListener('click', (e) => {
        e.preventDefault();
        isLogin = !isLogin;
        document.getElementById('authTitle').textContent = isLogin ? 'Login' : 'Register';
        document.getElementById('authSubmit').textContent = isLogin ? 'Login' : 'Register';
        document.getElementById('nameGroup').style.display = isLogin ? 'none' : 'block';
        document.getElementById('authToggleText').textContent = 
            isLogin ? "Don't have an account?" : "Already have an account?";
        document.getElementById('authToggle').textContent = isLogin ? 'Register' : 'Login';
    });
    
    document.getElementById('authForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('email').value;
        const password = document.getElementById('password').value;
        const name = document.getElementById('name').value;
        
        try {
            if (isLogin) {
                await login(email, password);
            } else {
                await register(email, password, name);
            }
        } catch (e) {
            alert(e.message);
        }
    });
    
    document.getElementById('logoutBtn').addEventListener('click', logout);
    
    // Generate schedule
    document.getElementById('generateScheduleBtn').addEventListener('click', () => {
        // Set default dates
        const today = new Date();
        const nextWeek = new Date(today);
        nextWeek.setDate(today.getDate() + 7);
        
        document.getElementById('startDate').value = today.toISOString().split('T')[0];
        document.getElementById('endDate').value = nextWeek.toISOString().split('T')[0];
        
        openModal('scheduleModal');
    });
    
    document.getElementById('closeScheduleModal').addEventListener('click', () => {
        closeModal('scheduleModal');
    });
    
    document.getElementById('scheduleForm').addEventListener('submit', (e) => {
        e.preventDefault();
        generateSchedule({
            startDate: document.getElementById('startDate').value,
            endDate: document.getElementById('endDate').value,
            hoursPerDay: document.getElementById('hoursPerDay').value,
            startHour: document.getElementById('startHour').value,
            endHour: document.getElementById('endHour').value
        });
    });
    
    // Add subject
    document.getElementById('addSubjectBtn').addEventListener('click', () => {
        openModal('subjectModal');
    });
    
    document.getElementById('closeSubjectModal').addEventListener('click', () => {
        closeModal('subjectModal');
    });
    
    document.getElementById('subjectForm').addEventListener('submit', (e) => {
        e.preventDefault();
        addSubject({
            name: document.getElementById('subjectName').value,
            priority: document.getElementById('subjectPriority').value,
            examDate: document.getElementById('examDate').value,
            weeklyHours: document.getElementById('weeklyHours').value
        });
    });
    
    // Generate reminders
    document.getElementById('generateRemindersBtn').addEventListener('click', generateReminders);
    
    // Refresh analytics
    const refreshAnalyticsBtn = document.getElementById('refreshAnalyticsBtn');
    if (refreshAnalyticsBtn) {
        refreshAnalyticsBtn.addEventListener('click', loadAnalytics);
    }
    
    // Chat expand/collapse toggle
    const chatExpandBtn = document.getElementById('chatExpandBtn');
    if (chatExpandBtn) {
        chatExpandBtn.addEventListener('click', toggleChatExpand);
    }
    
    // Clear chat history
    const clearChatBtn = document.getElementById('clearChatBtn');
    if (clearChatBtn) {
        clearChatBtn.addEventListener('click', clearChatHistory);
    }
    
    // Chat
    document.getElementById('chatForm').addEventListener('submit', (e) => {
        e.preventDefault();
        const input = document.getElementById('chatInput');
        const message = input.value.trim();
        if (message) {
            sendChat(message);
            input.value = '';
        }
    });
    
    // Close modals on outside click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.style.display = 'none';
            }
        });
    });
});
