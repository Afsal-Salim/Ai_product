import { useMemo, useState } from 'react';

const navigationItems = [
  { id: 'dashboard', label: 'Dashboard', icon: '⌂' },
  { id: 'chat', label: 'AI Chat', icon: '◌' },
  { id: 'documents', label: 'Documents', icon: '▣' },
  { id: 'code', label: 'Code Generator', icon: '<>' },
  { id: 'agents', label: 'Agent Hub', icon: '◍' },
  { id: 'research', label: 'Research Lab', icon: '⌕' },
  { id: 'collab', label: 'Collaborate', icon: '◔' },
  { id: 'settings', label: 'Settings', icon: '⚙' },
];

const statCards = [
  { title: 'AI Conversations', value: '0', note: '+12% from last month', tone: 'purple' },
  { title: 'Documents', value: '0', note: '+8% from last month', tone: 'green' },
  { title: 'AI Agents', value: '0', note: '+23% from last month', tone: 'blue' },
  { title: 'Code Projects', value: '0', note: '+15% from last month', tone: 'violet' },
];

const quickActions = [
  { id: 'chat', title: 'Start AI Chat', subtitle: 'Begin a conversation with AI', tone: 'blue', icon: '◫' },
  { id: 'documents', title: 'Create Document', subtitle: 'Write with AI assistance', tone: 'green', icon: '▣' },
  { id: 'code', title: 'Generate Code', subtitle: 'Build applications with AI', tone: 'purple', icon: '<>' },
  { id: 'agents', title: 'Deploy Agent', subtitle: 'Create autonomous AI agents', tone: 'orange', icon: '◍' },
  { id: 'research', title: 'Research Topic', subtitle: 'Deep dive with AI research', tone: 'pink', icon: '⌕' },
  { id: 'collab', title: 'Collaborate', subtitle: 'Work together in real-time', tone: 'purple-alt', icon: '◔' },
];

const pageContent = {
  dashboard: {
    title: 'Welcome back',
    subtitle: 'Your comprehensive AI workspace is ready. What would you like to create today?',
  },
  chat: {
    title: 'AI Chat',
    subtitle: 'Launch and manage conversational workflows with grounded answers and agent assistance.',
  },
  documents: {
    title: 'Documents',
    subtitle: 'Upload, search, and organize business files with AI-assisted discovery.',
  },
  code: {
    title: 'Code Generator',
    subtitle: 'Generate code and application scaffolds from product requirements and system prompts.',
  },
  agents: {
    title: 'Agent Hub',
    subtitle: 'Deploy, monitor, and manage autonomous AI workflows and task execution.',
  },
  research: {
    title: 'Research Lab',
    subtitle: 'Explore source-backed research, synthesis, and strategic analysis workflows.',
  },
  collab: {
    title: 'Collaborate',
    subtitle: 'Coordinate team work, reviews, and multi-user productivity from one workspace.',
  },
  settings: {
    title: 'Settings',
    subtitle: 'Configure workspaces, users, security, and automation preferences.',
  },
};

const chatMessages = [
  {
    id: 1,
    sender: 'assistant',
    text: 'Hello! I can help you with business workflows, research, document Q&A, and AI-powered actions.',
  },
  {
    id: 2,
    sender: 'user',
    text: 'Find customers with overdue invoices and prepare reminder emails.',
  },
  {
    id: 3,
    sender: 'assistant',
    text: 'I can do that. I will identify overdue accounts, pull the relevant policy context, and draft a follow-up email for approval before sending.',
  },
];

const chatSuggestions = [
  'Help me prep for my next meeting',
  'Tell me about my recent customers in Stripe',
  'Draft a product changelog based on recently closed PRs',
  'Summarize my calendar for the next week',
];

const chatHistory = [
  'Customer overdue summary',
  'Invoice analysis report',
  'Policy compliance check',
  'Customer follow-up email',
  'Sales pipeline notes',
];

function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [historyOpen, setHistoryOpen] = useState(true);

  const currentPage = useMemo(() => pageContent[activePage], [activePage]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-row">
          <div className="brand-mark">Y</div>
          <div className="brand-text">
            <span>YETR</span>
            <small>BY YETIAI</small>
          </div>
        </div>

        <nav className="nav-menu" aria-label="Sidebar navigation">
          {navigationItems.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${activePage === item.id ? 'active' : ''}`}
              onClick={() => setActivePage(item.id)}
            >
              <span className="nav-icon">{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="footer-label">Quick Actions</div>
          <button className="mini-action" type="button" onClick={() => setActivePage('chat')}>
            New Chat
          </button>
          <button className="mini-action" type="button" onClick={() => setActivePage('agents')}>
            Create Agent
          </button>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <h1>{activePage === 'dashboard' ? 'Dashboard' : currentPage.title}</h1>
        </header>

        {activePage === 'dashboard' ? (
          <>
            <section className="welcome-block">
              <h2>Welcome back</h2>
              <p>{currentPage.subtitle}</p>

              <div className="stats-grid">
                {statCards.map((card) => (
                  <div key={card.title} className={`stat-card ${card.tone}`}>
                    <div className="stat-header">{card.title}</div>
                    <div className="stat-value">{card.value}</div>
                    <div className="stat-note">{card.note}</div>
                  </div>
                ))}
              </div>
            </section>

            <section className="quick-actions-panel">
              <h3>Quick Actions</h3>
              <div className="quick-actions-grid">
                {quickActions.map((action) => (
                  <button
                    key={action.id}
                    type="button"
                    className={`quick-action ${action.tone}`}
                    onClick={() => setActivePage(action.id)}
                  >
                    <span className="action-icon">{action.icon}</span>
                    <div className="action-copy">
                      <span className="action-title">{action.title}</span>
                      <span className="action-subtitle">{action.subtitle}</span>
                    </div>
                  </button>
                ))}
              </div>
            </section>

            <section className="lower-grid">
              <div className="panel recent-panel">
                <h3>Recent Activity</h3>
                <ul className="activity-list">
                  <li>
                    <span className="dot blue" />
                    <div>
                      <strong>New conversation started</strong>
                      <small>2 minutes ago</small>
                    </div>
                  </li>
                  <li>
                    <span className="dot purple" />
                    <div>
                      <strong>Project proposal created</strong>
                      <small>1 hour ago</small>
                    </div>
                  </li>
                  <li>
                    <span className="dot green" />
                    <div>
                      <strong>Research agent deployed</strong>
                      <small>3 hours ago</small>
                    </div>
                  </li>
                  <li>
                    <span className="dot orange" />
                    <div>
                      <strong>React component generated</strong>
                      <small>5 hours ago</small>
                    </div>
                  </li>
                </ul>
              </div>

              <div className="panel insights-panel">
                <h3>AI Usage Insights</h3>
                <div className="metric-row">
                  <label>Chat Sessions</label>
                  <span>24 this week</span>
                </div>
                <div className="progress purple"><span style={{ width: '76%' }} /></div>

                <div className="metric-row">
                  <label>Code Generated</label>
                  <span>12 projects</span>
                </div>
                <div className="progress purple"><span style={{ width: '45%' }} /></div>

                <div className="metric-row">
                  <label>Agents Deployed</label>
                  <span>8 active</span>
                </div>
                <div className="progress green"><span style={{ width: '64%' }} /></div>
              </div>
            </section>
          </>
        ) : activePage === 'chat' ? (
          <section className="chat-layout">
            <div className="chat-shell">
              <div className="chat-header">
                <div className="chat-header-text">
                  <span className="eyebrow-subpage">Nexus AI</span>
                  <h2>AI Chat</h2>
                </div>
                <button type="button" className="ghost-button">
                  New Conversation
                </button>
              </div>

              <div className="welcome-chat-box">
                <div className="brand-badge">
                  <span className="flash-icon">⚡</span>
                  <span>Syngulr</span>
                </div>
                <h3>Hi, I&apos;m Atlas.</h3>
                <p>I run the team at Workspace. Ask anything to get started.</p>
              </div>

              <div className="chat-suggestions-grid">
                {chatSuggestions.map((suggestion) => (
                  <button key={suggestion} type="button" className="suggestion-card">
                    {suggestion}
                  </button>
                ))}
              </div>

              <div className="composer-wrap">
                <div className="composer-box">
                  <input
                    type="text"
                    placeholder="Ask anything..."
                    aria-label="Chat input"
                  />

                  <div className="composer-actions">
                    <button type="button" className="icon-button" aria-label="Upload file">◌</button>
                    <button type="button" className="icon-button" aria-label="Add attachment">◫</button>
                    <button type="button" className="send-button">↑</button>
                  </div>
                </div>
              </div>
            </div>

            {historyOpen && (
              <aside className="history-panel">
                <div className="history-header">
                  <h3>History</h3>
                  <button type="button" className="close-history" onClick={() => setHistoryOpen(false)}>
                    ×
                  </button>
                </div>

                <div className="history-list">
                  {chatHistory.map((entry) => (
                    <button key={entry} type="button" className="history-item">
                      {entry}
                    </button>
                  ))}
                </div>
              </aside>
            )}

            {!historyOpen && (
              <button type="button" className="history-toggle" onClick={() => setHistoryOpen(true)}>
                History
              </button>
            )}
          </section>
        ) : (
          <section className="subpage-panel">
            <div className="subpage-header">
              <div>
                <p className="eyebrow-subpage">Workspace</p>
                <h2>{currentPage.title}</h2>
              </div>
            </div>
            <p className="subpage-copy">{currentPage.subtitle}</p>

            <div className="subpage-card">
              <div className="subpage-surface">
                <div className="surface-tag">Ready</div>
                <h4>{currentPage.title} overview</h4>
                <p>
                  This workspace is ready for next steps. You can continue with AI orchestration,
                  document workflows, or operational automation from here.
                </p>
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
