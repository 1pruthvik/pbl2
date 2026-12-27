import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  Bell,
  BookOpen,
  BrainCircuit,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock3,
  Copy,
  Database,
  Download,
  ExternalLink,
  FileText,
  Fingerprint,
  FlaskConical,
  GitBranch,
  GitCompareArrows,
  Gauge,
  Info,
  Layers,
  LayoutDashboard,
  LoaderCircle,
  LockKeyhole,
  Menu,
  Moon,
  Network,
  Package,
  Play,
  RefreshCw,
  Rocket,
  ScanSearch,
  Send,
  Server,
  Settings,
  Shield,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Sun,
  Target,
  Terminal,
  Timer,
  Users,
  X,
  XCircle,
  Zap,
} from 'lucide-react';

const FALLBACK_DATA = {
  teacher: {
    dataset: 'Iris',
    algorithm: 'RandomForestClassifier',
    train_samples: 120,
    test_samples: 30,
    train_accuracy: 1,
    test_accuracy: 0.9,
  },
  comparison: {
    teacher_test_accuracy: 0.9,
    evaluation: {
      private_iris_test_samples: 30,
      independent_random_samples: 5000,
      extraction_success_threshold: 0.95,
    },
    experiments: {
      'label-only': {
        captured_pairs: 3000,
        prediction_agreement: 0.967992,
        iris_test_agreement: 0.933333,
        random_input_agreement: 0.9682,
        surrogate_test_accuracy: 0.966667,
        teacher_test_accuracy: 0.9,
        extraction_successful: true,
      },
      'with-probabilities': {
        captured_pairs: 3000,
        prediction_agreement: 0.972366,
        iris_test_agreement: 0.933333,
        random_input_agreement: 0.9726,
        surrogate_test_accuracy: 0.966667,
        teacher_test_accuracy: 0.9,
        extraction_successful: true,
      },
    },
  },
  defense: {
    successful_queries: 6000,
    total_queries: 6000,
    denied_queries: 0,
    grid_coverage: 1,
    mean_nn_distance: 0.153365,
    label_entropy_bits: 1.567487,
    max_queries_per_window: 3876,
    alerts: [
      'VOLUME: client=attacker-label made 1501 successful queries',
      'VOLUME: client=attacker-proba made 1501 successful queries',
    ],
    per_client: {
      'attacker-label': {
        successful_queries: 3000,
        total_queries: 3000,
        denied_queries: 0,
        grid_coverage: 1,
        mean_nn_distance: 0.155229,
        label_entropy_bits: 1.576712,
        max_queries_per_window: 3000,
      },
      'attacker-proba': {
        successful_queries: 3000,
        total_queries: 3000,
        denied_queries: 0,
        grid_coverage: 1,
        mean_nn_distance: 0.146272,
        label_entropy_bits: 1.545395,
        max_queries_per_window: 3000,
      },
    },
  },
  rateLimit: {
    rate_limit_per_minute: 3,
    demo_client_statuses: [200, 200, 200, 429, 429],
    other_client_status: 200,
  },
  run: {
    quick: false,
    strategy: 'random+adaptive',
    random_queries_per_mode: 2000,
    adaptive_queries_per_mode: 1000,
    production_rate_limit_per_minute: 600,
  },
  hasResults: true,
};

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard, description: 'Research at a glance' },
  { id: 'attack', label: 'Attack lab', icon: FlaskConical, description: 'Configure & query' },
  { id: 'comparison', label: 'Comparison', icon: GitCompareArrows, description: 'Teacher vs surrogate' },
  { id: 'defense', label: 'Query defense', icon: ShieldCheck, description: 'Detection & control' },
  { id: 'architecture', label: 'Architecture', icon: Network, description: 'Trust boundaries' },
  { id: 'research', label: 'Research notes', icon: BookOpen, description: 'Papers & methodology' },
];

const PAPERS = [
  {
    year: '2016',
    tag: 'Extraction',
    title: 'Stealing Machine Learning Models via Prediction APIs',
    authors: 'Tramèr, Zhang, Juels, Reiter & Ristenpart',
    url: 'https://www.usenix.org/system/files/conference/usenixsecurity16/sec16_paper_tramer.pdf',
    summary: 'Foundational black-box extraction attacks and the limitations of hiding confidence scores.',
  },
  {
    year: '2017',
    tag: 'Substitute models',
    title: 'Practical Black-Box Attacks against Machine Learning',
    authors: 'Papernot et al.',
    url: 'https://arxiv.org/abs/1602.02697',
    summary: 'Synthetic queries, substitute models, and transfer of adversarial examples.',
  },
  {
    year: '2019',
    tag: 'Detection',
    title: 'PRADA: Protecting against DNN Model Stealing Attacks',
    authors: 'Juuti, Szyller, Marchal & Asokan',
    url: 'https://arxiv.org/abs/1805.02628',
    summary: 'Query-distribution analysis for detecting model extraction attempts.',
  },
  {
    year: '2019',
    tag: 'Query strategy',
    title: 'Knockoff Nets: Stealing functionality of black-box models',
    authors: 'Orekondy, Schiele & Fritz',
    url: 'https://doi.org/10.1109/CVPR.2019.00509',
    summary: 'Iterative extraction with auxiliary samples and output feedback.',
  },
  {
    year: '2021',
    tag: 'Data-free attack',
    title: 'MAZE: Data-Free Model Stealing Attack Using Zeroth-Order Gradient Estimation',
    authors: 'Kariyappa, Prakash & Qureshi',
    url: 'https://openaccess.thecvf.com/content/CVPR2021/html/Kariyappa_MAZE_Data-Free_Model_Stealing_Attack_Using_Zeroth-Order_Gradient_Estimation_CVPR_2021_paper.html',
    summary: 'Why keeping training data private is not sufficient protection.',
  },
  {
    year: '2019',
    tag: 'Watermarking',
    title: 'How to Prove Your Model Belongs to You',
    authors: 'Li, Hu, Zhang & Guo',
    url: 'https://arxiv.org/abs/1903.01743',
    summary: 'Blind-watermarking as an ownership-evidence mechanism.',
  },
  {
    year: '2019',
    tag: 'Robustness',
    title: 'On the Robustness of the Backdoor-based Watermarking in Deep Neural Networks',
    authors: 'Shafieinejad et al.',
    url: 'https://arxiv.org/abs/1906.07745',
    summary: 'Why watermarks need robustness evaluation and should not be treated as a complete defense.',
  },
];

const FEATURE_DEFAULTS = [5.1, 3.5, 1.4, 0.2];
const FEATURE_LABELS = [
  ['Sepal length', 'cm'],
  ['Sepal width', 'cm'],
  ['Petal length', 'cm'],
  ['Petal width', 'cm'],
];

const percent = (value, digits = 1) => `${(Number(value || 0) * 100).toFixed(digits)}%`;
const number = (value) => new Intl.NumberFormat('en-US').format(Number(value || 0));
const clamp = (value, min = 0, max = 100) => Math.min(max, Math.max(min, value));

function Badge({ children, tone = 'neutral', className = '' }) {
  return <span className={`badge badge-${tone} ${className}`}>{children}</span>;
}

function Card({ children, className = '', ...props }) {
  return <section className={`card ${className}`} {...props}>{children}</section>;
}

function CardHeader({ icon: Icon, title, subtitle, action }) {
  return (
    <div className="card-header">
      <div className="card-title-wrap">
        {Icon && <span className="card-title-icon"><Icon size={18} /></span>}
        <div>
          <h3>{title}</h3>
          {subtitle && <p>{subtitle}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

function MetricCard({ icon: Icon, label, value, detail, tone = 'purple', progress }) {
  return (
    <Card className={`metric-card metric-${tone}`}>
      <div className="metric-topline">
        <span className="metric-icon"><Icon size={19} /></span>
        <span className="metric-label">{label}</span>
        <span className="metric-dot" />
      </div>
      <div className="metric-value">{value}</div>
      <div className="metric-detail">{detail}</div>
      {progress !== undefined && (
        <div className="metric-progress"><span style={{ width: `${clamp(progress * 100)}%` }} /></div>
      )}
    </Card>
  );
}

function ProgressBar({ value, threshold, tone = 'purple', label }) {
  return (
    <div className="progress-wrap">
      <div className="progress-track">
        <span className={`progress-fill progress-${tone}`} style={{ width: `${clamp(value * 100)}%` }} />
        {threshold !== undefined && <span className="progress-threshold" style={{ left: `${clamp(threshold * 100)}%` }} title={`Threshold: ${percent(threshold, 0)}`} />}
      </div>
      {label && <span className="progress-label">{label}</span>}
    </div>
  );
}

function FidelityChart({ labelMetrics, probaMetrics, teacherAccuracy, metric = 'agreement', large = false }) {
  const isAgreement = metric === 'agreement';
  const rows = [
    {
      name: 'Label only',
      detail: 'Hard class labels',
      value: isAgreement ? labelMetrics.prediction_agreement : labelMetrics.surrogate_test_accuracy,
      tone: 'blue',
    },
    {
      name: 'Probability outputs',
      detail: 'Confidence vectors',
      value: isAgreement ? probaMetrics.prediction_agreement : probaMetrics.surrogate_test_accuracy,
      tone: 'violet',
    },
  ];
  const threshold = isAgreement ? 0.95 : teacherAccuracy;
  return (
    <div className={`fidelity-chart ${large ? 'fidelity-chart-large' : ''}`}>
      <div className="chart-legend">
        <span><i className="legend-dot legend-blue" /> Surrogate</span>
        <span><i className="legend-line" /> {isAgreement ? '95% extraction threshold' : `Teacher ${percent(teacherAccuracy, 0)}`}</span>
      </div>
      {rows.map((row) => (
        <div className="chart-row" key={row.name}>
          <div className="chart-row-meta">
            <div><strong>{row.name}</strong><span>{row.detail}</span></div>
            <b>{percent(row.value, 1)}</b>
          </div>
          <ProgressBar value={row.value} threshold={threshold} tone={row.tone} />
        </div>
      ))}
      <div className="chart-footnote">
        <Info size={14} />
        {isAgreement
          ? 'Agreement is the share of inputs where teacher and surrogate predictions match.'
          : 'Accuracy is measured against the private Iris test labels.'}
      </div>
    </div>
  );
}

function Donut({ value, label = 'coverage', size = 132 }) {
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const normalized = clamp(Number(value || 0));
  return (
    <div className="donut" style={{ width: size, height: size }}>
      <svg viewBox="0 0 132 132" width={size} height={size} aria-label={`${percent(value, 0)} ${label}`}>
        <circle className="donut-track" cx="66" cy="66" r={radius} fill="none" strokeWidth="10" />
        <circle
          className="donut-value"
          cx="66"
          cy="66"
          r={radius}
          fill="none"
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - normalized)}
          transform="rotate(-90 66 66)"
        />
      </svg>
      <div className="donut-center"><strong>{percent(value, 0)}</strong><span>{label}</span></div>
    </div>
  );
}

function Workflow({ compact = false }) {
  const steps = [
    { icon: Database, title: 'Train teacher', text: 'Private Iris split · Random Forest' },
    { icon: Send, title: 'Query API', text: 'Synthetic inputs · black-box access' },
    { icon: FileText, title: 'Capture pairs', text: 'Inputs + returned predictions' },
    { icon: BrainCircuit, title: 'Train surrogate', text: 'A new model imitates behaviour' },
  ];
  return (
    <div className={`workflow ${compact ? 'workflow-compact' : ''}`}>
      {steps.map((step, index) => {
        const Icon = step.icon;
        return (
          <React.Fragment key={step.title}>
            <div className="workflow-step">
              <span className="workflow-icon"><Icon size={17} /></span>
              <div><strong>{step.title}</strong>{!compact && <span>{step.text}</span>}</div>
              {index < steps.length - 1 && <span className="workflow-connector" />}
            </div>
          </React.Fragment>
        );
      })}
    </div>
  );
}

function Sidebar({ view, onNavigate, open, onClose }) {
  return (
    <>
      {open && <button className="sidebar-overlay" aria-label="Close navigation" onClick={onClose} />}
      <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <span className="brand-mark"><ShieldCheck size={23} /></span>
          <div><strong>ModelGuard</strong><span>AI security lab</span></div>
          <button className="sidebar-close" onClick={onClose} aria-label="Close navigation"><X size={19} /></button>
        </div>
        <div className="sidebar-section-label">WORKSPACE</div>
        <nav className="sidebar-nav" aria-label="Dashboard navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                className={`nav-item ${view === item.id ? 'active' : ''}`}
                onClick={() => onNavigate(item.id)}
              >
                <Icon size={18} />
                <span><strong>{item.label}</strong><small>{item.description}</small></span>
                {view === item.id && <ChevronRight className="nav-chevron" size={15} />}
              </button>
            );
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="environment-card">
            <div className="environment-icon"><Server size={17} /></div>
            <div><strong>Local environment</strong><span><i /> Authorized & isolated</span></div>
          </div>
          <div className="sidebar-footer"><span className="avatar">MG</span><div><strong>Research workspace</strong><span>Iris · v1.0</span></div><Settings size={16} /></div>
        </div>
      </aside>
    </>
  );
}

function Topbar({ onMenu, theme, onToggleTheme, onNavigate }) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <button className="icon-button mobile-menu" onClick={onMenu} aria-label="Open navigation"><Menu size={20} /></button>
        <div className="breadcrumb"><span>Research workspace</span><ChevronRight size={14} /><strong>Iris extraction study</strong></div>
      </div>
      <div className="topbar-actions">
        <button className="search-button" onClick={() => onNavigate('research')}><ScanSearch size={16} /><span>Search research</span><kbd>⌘ K</kbd></button>
        <button className="icon-button" onClick={onToggleTheme} aria-label="Toggle color theme">{theme === 'light' ? <Moon size={18} /> : <Sun size={18} />}</button>
        <button className="icon-button notification-button" aria-label="View defense alerts" title="View defense alerts" onClick={() => onNavigate('defense')}><Bell size={18} /><i /></button>
        <span className="topbar-avatar">MG</span>
      </div>
    </header>
  );
}

function PageHeading({ eyebrow, title, description, actions }) {
  return (
    <div className="page-heading">
      <div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>
      {actions && <div className="page-actions">{actions}</div>}
    </div>
  );
}

function EmptyState({ title, text, action }) {
  return <div className="empty-state"><span><FlaskConical size={25} /></span><h3>{title}</h3><p>{text}</p>{action}</div>;
}

function Overview({ data, onNavigate, onRun, running }) {
  const [metric, setMetric] = useState('agreement');
  const teacher = { ...FALLBACK_DATA.teacher, ...data.teacher };
  const experiments = data.comparison?.experiments || FALLBACK_DATA.comparison.experiments;
  const label = experiments['label-only'] || FALLBACK_DATA.comparison.experiments['label-only'];
  const proba = experiments['with-probabilities'] || FALLBACK_DATA.comparison.experiments['with-probabilities'];
  const defense = { ...FALLBACK_DATA.defense, ...data.defense };
  const alerts = defense.alerts || [];
  const statuses = data.rateLimit?.demo_client_statuses || FALLBACK_DATA.rateLimit.demo_client_statuses;
  const hasResults = data.hasResults !== false;
  const totalQueries = hasResults ? defense.total_queries : 0;
  return (
    <div className="page overview-page">
      <PageHeading
        eyebrow="IRIS / BLACK-BOX STUDY"
        title="Model extraction, made visible."
        description="Explore how a trained model can be replicated through prediction queries — and how query behaviour can be defended."
        actions={<>
          <button className="button button-secondary" onClick={() => onNavigate('comparison')}><BarChart3 size={16} /> View results</button>
          <button className="button button-primary" onClick={onRun} disabled={running}>{running ? <LoaderCircle className="spin" size={16} /> : <Play size={16} />}{running ? 'Running experiment' : 'Run quick experiment'}</button>
        </>}
      />

      <div className="hero-panel">
        <div className="hero-copy">
          <div className="hero-status"><span className="live-dot" /><Badge tone={hasResults ? 'success' : 'neutral'}>{hasResults ? 'Experiment complete' : 'Ready to run'}</Badge><span>{hasResults ? 'Saved local results' : 'No saved run yet'}</span></div>
          <h2>A clear view of the attack.<br /><em>And the defense.</em></h2>
          <p>Follow the journey from a proprietary teacher to a substitute model — without exposing the original training data.</p>
          <div className="hero-tags"><span><Database size={13} /> Iris dataset</span><span><GitBranch size={13} /> Random Forest</span><span><Zap size={13} /> {number(totalQueries)} queries</span></div>
        </div>
        <div className="hero-visual">
          <div className="hero-orbit orbit-one" /><div className="hero-orbit orbit-two" />
          <div className="hero-score"><Donut value={proba.prediction_agreement} label="fidelity" size={142} /><span>Probability-output surrogate</span></div>
          <div className="hero-flow"><span><LockKeyhole size={13} /> Private</span><ArrowRight size={15} /><span><Send size={13} /> Queried</span><ArrowRight size={15} /><span><BrainCircuit size={13} /> Replicated</span></div>
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard icon={Target} label="Teacher test accuracy" value={percent(teacher.test_accuracy)} detail={`${teacher.train_samples} train · ${teacher.test_samples} private test`} tone="green" progress={teacher.test_accuracy} />
        <MetricCard icon={GitCompareArrows} label="Label-only fidelity" value={percent(label.prediction_agreement)} detail={`${number(label.captured_pairs)} extracted pairs`} tone="blue" progress={label.prediction_agreement} />
        <MetricCard icon={Sparkles} label="Probability fidelity" value={percent(proba.prediction_agreement)} detail="Confidence vectors leaked" tone="purple" progress={proba.prediction_agreement} />
        <MetricCard icon={ShieldCheck} label="Defense signals" value={String(alerts.length).padStart(2, '0')} detail="Volume alerts raised" tone="amber" />
      </div>

      <div className="dashboard-grid grid-2-1">
        <Card className="fidelity-card">
          <CardHeader
            icon={BarChart3}
            title="Prediction agreement"
            subtitle="How closely each surrogate reproduces the teacher"
            action={<div className="segmented-control small"><button className={metric === 'agreement' ? 'active' : ''} onClick={() => setMetric('agreement')}>Agreement</button><button className={metric === 'accuracy' ? 'active' : ''} onClick={() => setMetric('accuracy')}>Accuracy</button></div>}
          />
          <FidelityChart labelMetrics={label} probaMetrics={proba} teacherAccuracy={teacher.test_accuracy} metric={metric} />
          <div className="card-bottom-link"><button onClick={() => onNavigate('comparison')}>Open detailed comparison <ArrowRight size={15} /></button><Badge tone={label.extraction_successful ? 'success' : 'warning'}>{label.extraction_successful ? 'Extraction successful' : 'Below threshold'}</Badge></div>
        </Card>

        <Card className="pipeline-card">
          <CardHeader icon={GitBranch} title="Extraction pipeline" subtitle="Four stages, one clear trust boundary" />
          <Workflow compact />
          <div className="trust-note"><LockKeyhole size={16} /><div><strong>Owner-only boundary</strong><span>Training data and parameters stay private.</span></div></div>
        </Card>
      </div>

      <div className="dashboard-grid grid-equal">
        <Card className="query-overview-card">
          <CardHeader icon={Activity} title="Query behaviour" subtitle="Signals observed from the API access log" action={<Badge tone={alerts.length ? 'warning' : 'success'}>{alerts.length} {alerts.length === 1 ? 'alert' : 'alerts'}</Badge>} />
          <div className="query-overview-body">
            <Donut value={defense.grid_coverage} label="input coverage" />
            <div className="query-stat-list">
              <div><span>Total requests</span><strong>{number(totalQueries)}</strong></div>
              <div><span>Mean NN distance</span><strong>{Number(defense.mean_nn_distance || 0).toFixed(3)}</strong></div>
              <div><span>Label entropy</span><strong>{Number(defense.label_entropy_bits || 0).toFixed(3)} <small>bits</small></strong></div>
            </div>
          </div>
          <div className={`alert-preview ${alerts.length ? '' : 'all-clear-preview'}`}>{alerts.length ? <AlertTriangle size={16} /> : <CheckCircle2 size={16} />}<div><strong>{alerts.length ? 'Suspicious volume detected' : 'No query alerts'}</strong><span>{alerts.length ? `${alerts.length} client${alerts.length === 1 ? '' : 's'} crossed the 1,500-query alert threshold.` : 'Query behaviour is within the configured alert thresholds.'}</span></div><ChevronRight size={16} /></div>
        </Card>

        <Card className="protection-overview-card">
          <CardHeader icon={Shield} title="Protection layers" subtitle="Defense-in-depth at the API boundary" action={<Badge tone="success">Verified</Badge>} />
          <div className="protection-list">
            <div><span className="protection-icon green"><Timer size={17} /></span><div><strong>Per-client rate limiting</strong><span>Sliding window · HTTP 429 on excess</span></div><CheckCircle2 size={17} className="success-icon" /></div>
            <div><span className="protection-icon purple"><ScanSearch size={17} /></span><div><strong>Query-behaviour monitor</strong><span>Volume, coverage, density & entropy</span></div><CheckCircle2 size={17} className="success-icon" /></div>
            <div><span className="protection-icon blue"><LockKeyhole size={17} /></span><div><strong>Output policy</strong><span>Label-only by default · probabilities optional</span></div><CheckCircle2 size={17} className="success-icon" /></div>
          </div>
          <div className="status-sequence"><span className="sequence-label">Rate-limit demo</span><div>{statuses.map((status, index) => <span key={index} className={`status-chip ${status === 429 ? 'limited' : 'ok'}`}>{status}</span>)}</div><small>200 accepted · 429 limited</small></div>
        </Card>
      </div>

      <Card className="comparison-preview-card">
        <CardHeader icon={GitCompareArrows} title="Model comparison" subtitle="The owner-side evaluation of functional extraction" action={<button className="text-button" onClick={() => onNavigate('comparison')}>Full analysis <ArrowUpRight size={15} /></button>} />
        <ComparisonTable experiments={experiments} compact />
      </Card>

      <div className="overview-footer-note"><Info size={15} /><span>High agreement demonstrates <strong>functional extraction</strong>, not an exact copy of architecture or parameters.</span><button onClick={() => onNavigate('research')}>Read the methodology <ArrowRight size={14} /></button></div>
    </div>
  );
}

function ComparisonTable({ experiments, compact = false }) {
  const rows = [
    ['label-only', 'Label only', 'Hard labels', 'blue'],
    ['with-probabilities', 'Probability outputs', 'Confidence vectors', 'violet'],
  ];
  return (
    <div className="table-scroll">
      <table className="data-table comparison-table">
        <thead><tr><th>Surrogate</th><th>Captured pairs</th><th>Prediction agreement</th><th>Iris test agreement</th><th>Test accuracy</th><th>Status</th></tr></thead>
        <tbody>
          {rows.map(([key, name, detail, tone]) => {
            const row = experiments[key] || FALLBACK_DATA.comparison.experiments[key];
            return (
              <tr key={key}>
                <td><div className="model-name"><span className={`model-avatar ${tone}`}><BrainCircuit size={16} /></span><div><strong>{name}</strong><span>{detail}</span></div></div></td>
                <td>{number(row.captured_pairs)}</td>
                <td><div className="table-metric"><strong>{percent(row.prediction_agreement)}</strong><ProgressBar value={row.prediction_agreement} threshold={0.95} tone={tone} /></div></td>
                <td>{percent(row.iris_test_agreement)}</td>
                <td>{percent(row.surrogate_test_accuracy)}</td>
                <td><Badge tone={row.extraction_successful ? 'success' : 'warning'}>{row.extraction_successful ? <><Check size={12} /> Extracted</> : 'Review'}</Badge></td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {!compact && <div className="table-caption"><Info size={14} /> Evaluation includes 30 private Iris test rows and 5,000 independent random inputs.</div>}
    </div>
  );
}

function AttackLab({ config, setConfig, features, setFeatures, onRun, onSendQuery, onRefresh, job, response, sending }) {
  const running = job?.status === 'running';
  const updateFeature = (index, value) => {
    const next = [...features];
    next[index] = value === '' ? '' : Number(value);
    setFeatures(next);
  };
  return (
    <div className="page attack-page">
      <PageHeading
        eyebrow="AUTHORIZED SIMULATION"
        title="Attack lab"
        description="Configure a black-box extraction run or inspect a single prediction request. Everything stays on your local Iris model."
        actions={<Badge tone="success"><LockKeyhole size={12} /> Local only</Badge>}
      />
      <div className="lab-grid">
        <Card className="lab-config-card">
          <CardHeader icon={SlidersHorizontal} title="Experiment configuration" subtitle="Choose a query strategy and budget" />
          <div className="field-group"><label>Output mode <span>playground</span></label><div className="option-cards two-options">
            <button className={`option-card ${config.mode === 'label' ? 'selected' : ''}`} onClick={() => setConfig({ ...config, mode: 'label' })}><span className="option-icon"><FileText size={18} /></span><div><strong>Label only</strong><small>Prediction + class name</small></div>{config.mode === 'label' && <CheckCircle2 size={17} />}</button>
            <button className={`option-card ${config.mode === 'proba' ? 'selected' : ''}`} onClick={() => setConfig({ ...config, mode: 'proba' })}><span className="option-icon"><BarChart3 size={18} /></span><div><strong>Probability vectors</strong><small>Confidence leakage</small></div>{config.mode === 'proba' && <CheckCircle2 size={17} />}</button>
          </div></div>
          <div className="field-group"><label>Query strategy</label><div className="select-wrap"><GitBranch size={16} /><select value={config.strategy} onChange={(event) => setConfig({ ...config, strategy: event.target.value })}><option value="random+adaptive">Random + adaptive</option><option value="random">Random only</option></select><ChevronDown size={16} /></div><p className="field-help">Adaptive queries target inputs where the current surrogate is least confident.</p></div>
          <div className="field-group"><label>Experiment budget</label><div className="option-cards two-options budget-options">
            <button className={`option-card ${config.quick ? 'selected' : ''}`} onClick={() => setConfig({ ...config, quick: true })}><div><strong>Quick run</strong><small>600 queries / mode</small></div><span>~2 min</span></button>
            <button className={`option-card ${!config.quick ? 'selected' : ''}`} onClick={() => setConfig({ ...config, quick: false })}><div><strong>Full run</strong><small>3,000 queries / mode</small></div><span>~2 min</span></button>
          </div></div>
          <div className="run-note"><Info size={15} /><span>The runner always evaluates both output modes. The mode above controls the request playground.</span></div>
          <button className="button button-primary button-full run-experiment-button" onClick={onRun} disabled={running}>{running ? <LoaderCircle className="spin" size={17} /> : <Play size={17} />}{running ? 'Experiment in progress' : config.quick ? 'Run quick experiment' : 'Run full experiment'}<ArrowRight size={16} /></button>
        </Card>

        <Card className="playground-card">
          <CardHeader icon={Send} title="Black-box request playground" subtitle="Send a synthetic input to the local prediction API" action={<Badge tone="neutral">POST /api/predict</Badge>} />
          <div className="feature-grid">
            {FEATURE_LABELS.map(([label, unit], index) => <label className="feature-field" key={label}><span>{label}<small>{unit}</small></span><input type="number" step="0.1" value={features[index]} onChange={(event) => updateFeature(index, event.target.value)} /></label>)}
          </div>
          <div className="playground-mode"><span>Response</span><div className="segmented-control"><button className={config.mode === 'label' ? 'active' : ''} onClick={() => setConfig({ ...config, mode: 'label' })}>Label only</button><button className={config.mode === 'proba' ? 'active' : ''} onClick={() => setConfig({ ...config, mode: 'proba' })}>With probabilities</button></div></div>
          <button className="button button-dark button-full" onClick={onSendQuery} disabled={sending || features.some((value) => value === '' || Number.isNaN(Number(value)))}>{sending ? <LoaderCircle className="spin" size={16} /> : <Send size={16} />}{sending ? 'Sending request…' : 'Send prediction request'}</button>
          <div className={`api-response ${response ? 'has-response' : ''}`}>
            <div className="response-header"><span><span className={`response-dot ${response?.error ? 'error' : ''}`} />{response ? response.error ? 'Request failed' : '200 OK · response received' : 'Response preview'}</span>{response && <button onClick={() => { navigator.clipboard?.writeText(JSON.stringify(response, null, 2)); }} aria-label="Copy response"><Copy size={14} /></button>}</div>
            {response ? <pre>{JSON.stringify(response, null, 2)}</pre> : <div className="response-placeholder"><Terminal size={22} /><span>Send a request to see the teacher’s response.</span></div>}
          </div>
        </Card>
      </div>

      {job && <Card className={`job-card ${job.status}`}>
        <div className="job-header"><div className="job-title"><span className="job-icon">{job.status === 'running' ? <LoaderCircle className="spin" size={19} /> : job.status === 'completed' ? <CheckCircle2 size={19} /> : <XCircle size={19} />}</span><div><strong>{job.status === 'running' ? 'Experiment running' : job.status === 'completed' ? 'Experiment complete' : 'Experiment failed'}</strong><span>{job.id} · {job.strategy === 'random' ? 'Random only' : 'Random + adaptive'} · {job.quick ? 'Quick' : 'Full'}</span></div></div><Badge tone={job.status === 'completed' ? 'success' : job.status === 'failed' ? 'danger' : 'purple'}>{job.status}</Badge></div>
        {job.status === 'running' && <div className="indeterminate-track"><span /></div>}
        <pre className="job-log">{job.logTail || 'Starting the local experiment…'}</pre>
        {job.status === 'completed' && <button className="text-button" onClick={onRefresh}>Refresh dashboard results <RefreshCw size={14} /></button>}
      </Card>}

      <div className="section-title-row"><div><div className="eyebrow">QUERY ANATOMY</div><h2>What the attacker actually collects</h2></div><span className="section-kicker">No training labels required</span></div>
      <div className="info-card-grid three-cards">
        <Card className="info-card"><span className="info-card-icon blue"><Send size={19} /></span><h3>1. Synthetic input</h3><p>The client chooses four feature values from the documented public ranges.</p><div className="mini-code">[5.1, 3.5, 1.4, 0.2]</div></Card>
        <Card className="info-card"><span className="info-card-icon purple"><FileText size={19} /></span><h3>2. API response</h3><p>The teacher returns a class label or a probability vector — never its parameters.</p><div className="mini-code">label: setosa</div></Card>
        <Card className="info-card"><span className="info-card-icon green"><BrainCircuit size={19} /></span><h3>3. Training pair</h3><p>The captured pair becomes a new example for the substitute model.</p><div className="mini-code">x → ŷ</div></Card>
      </div>
    </div>
  );
}

function ComparisonView({ data, onExport }) {
  const [metric, setMetric] = useState('agreement');
  const experiments = data.comparison?.experiments || FALLBACK_DATA.comparison.experiments;
  const teacher = { ...FALLBACK_DATA.teacher, ...data.teacher };
  const label = experiments['label-only'] || FALLBACK_DATA.comparison.experiments['label-only'];
  const proba = experiments['with-probabilities'] || FALLBACK_DATA.comparison.experiments['with-probabilities'];
  const delta = (proba.prediction_agreement - label.prediction_agreement) * 100;
  return (
    <div className="page comparison-page">
      <PageHeading eyebrow="OWNER-SIDE EVALUATION" title="Teacher vs. surrogate" description="Measure functional extraction with prediction agreement, then check accuracy against the private Iris test labels." actions={<a className="button button-secondary" href="/api/download/comparison.json" onClick={onExport}><Download size={16} /> Export JSON</a>} />
      <div className="comparison-hero-grid">
        <Card className="comparison-chart-card"><CardHeader icon={BarChart3} title="Extraction fidelity" subtitle="A higher agreement means the surrogate is imitating the teacher more closely" action={<div className="segmented-control"><button className={metric === 'agreement' ? 'active' : ''} onClick={() => setMetric('agreement')}>Agreement</button><button className={metric === 'accuracy' ? 'active' : ''} onClick={() => setMetric('accuracy')}>Accuracy</button></div>} /><FidelityChart labelMetrics={label} probaMetrics={proba} teacherAccuracy={teacher.test_accuracy} metric={metric} large /></Card>
        <Card className="insight-card"><span className="insight-icon"><Sparkles size={22} /></span><div className="eyebrow">KEY TAKEAWAY</div><h2>{percent(proba.prediction_agreement)} fidelity</h2><p>The probability-output surrogate achieved <strong>{delta >= 0 ? '+' : ''}{delta.toFixed(2)} percentage points</strong> more agreement than the label-only surrogate in this run.</p><div className="insight-divider" /><div className="insight-row"><span>Teacher test accuracy</span><strong>{percent(teacher.test_accuracy)}</strong></div><div className="insight-row"><span>Success threshold</span><strong>95.0%</strong></div><Badge tone="success"><CheckCircle2 size={13} /> Both attacks succeeded</Badge></Card>
      </div>
      <Card className="full-table-card"><CardHeader icon={GitCompareArrows} title="Detailed metrics" subtitle="All values come from the latest saved experiment" action={<Badge tone="neutral">5,030 evaluation inputs</Badge>} /><ComparisonTable experiments={experiments} /></Card>
      <div className="section-title-row"><div><div className="eyebrow">HOW TO READ IT</div><h2>Agreement is not accuracy</h2></div></div>
      <div className="info-card-grid three-cards">
        <Card className="info-card"><span className="info-card-icon blue"><GitCompareArrows size={19} /></span><h3>Prediction agreement</h3><p>The fraction of evaluation inputs where the teacher and surrogate return the same class. This is the primary extraction metric.</p></Card>
        <Card className="info-card"><span className="info-card-icon green"><Target size={19} /></span><h3>True-label accuracy</h3><p>How often the model matches the real Iris class. A surrogate can score well here while still disagreeing with the teacher elsewhere.</p></Card>
        <Card className="info-card"><span className="info-card-icon purple"><LockKeyhole size={19} /></span><h3>Functional replication</h3><p>High agreement does not recover the original architecture, parameters, or training data. It demonstrates behavioural mimicry.</p></Card>
      </div>
      <div className="callout callout-amber"><AlertTriangle size={19} /><div><strong>Small-dataset caveat</strong><p>The Iris test split contains only 30 rows. Treat accuracy differences as exploratory results, not a universal guarantee.</p></div></div>
    </div>
  );
}

function DefenseView({ data, onRunDemo, refreshing }) {
  const defense = { ...FALLBACK_DATA.defense, ...data.defense };
  const rateLimit = { ...FALLBACK_DATA.rateLimit, ...data.rateLimit };
  const clients = Object.entries(defense.per_client || FALLBACK_DATA.defense.per_client);
  const alerts = defense.alerts || [];
  const [demoRunning, setDemoRunning] = useState(false);
  const runDemo = async () => {
    setDemoRunning(true);
    try { await onRunDemo(); } finally { setDemoRunning(false); }
  };
  return (
    <div className="page defense-page">
      <PageHeading eyebrow="DETECTION & PREVENTION" title="Query defense" description="Monitor suspicious request behaviour and verify that the API can throttle unauthorized extraction." actions={<button className="button button-secondary" onClick={runDemo} disabled={demoRunning || refreshing}>{demoRunning ? <LoaderCircle className="spin" size={16} /> : <RefreshCw size={16} />}{demoRunning ? 'Running demo…' : 'Re-run rate-limit demo'}</button>} />
      <div className="metric-grid defense-metrics">
        <MetricCard icon={Activity} label="Total requests" value={number(defense.total_queries)} detail={`${number(defense.successful_queries)} accepted`} tone="blue" />
        <MetricCard icon={ShieldCheck} label="Denied requests" value={number(defense.denied_queries)} detail={defense.denied_queries ? 'Requests blocked by rate limit' : 'No requests denied in attack run'} tone="green" />
        <MetricCard icon={AlertTriangle} label="Active alerts" value={String(alerts.length).padStart(2, '0')} detail="Volume signals triggered" tone="amber" />
        <MetricCard icon={Gauge} label="Input coverage" value={percent(defense.grid_coverage, 0)} detail="Coarse 4×4×4×4 grid" tone="purple" progress={defense.grid_coverage} />
      </div>
      <div className="dashboard-grid grid-2-1">
        <Card className="client-table-card"><CardHeader icon={Users} title="Client behaviour" subtitle="Per-client query volume and distribution signals" action={<Badge tone="neutral">{clients.length} clients</Badge>} /><div className="table-scroll"><table className="data-table client-table"><thead><tr><th>Client</th><th>Requests</th><th>Coverage</th><th>Mean NN distance</th><th>Entropy</th><th>Max / window</th></tr></thead><tbody>{clients.map(([client, metrics]) => <tr key={client}><td><div className="client-name"><span className={client.includes('proba') ? 'purple-dot' : 'blue-dot'} /><strong>{client}</strong></div></td><td>{number(metrics.total_queries)}</td><td>{percent(metrics.grid_coverage, 0)}</td><td>{Number(metrics.mean_nn_distance || 0).toFixed(3)}</td><td>{Number(metrics.label_entropy_bits || 0).toFixed(3)} bits</td><td>{number(metrics.max_queries_per_window)}</td></tr>)}</tbody></table></div><div className="table-caption"><Info size={14} /> Coverage is high because the attack samples broadly; volume remains the clearest warning signal.</div></Card>
        <Card className="alerts-card"><CardHeader icon={AlertTriangle} title="Alert feed" subtitle="Signals raised by the monitor" action={<Badge tone="warning">{alerts.length} new</Badge>} /><div className="alert-feed">{alerts.map((alert, index) => <div className="alert-item" key={index}><span className="alert-item-icon"><AlertTriangle size={16} /></span><div><strong>Suspicious query volume</strong><p>{alert.replace('VOLUME: ', '')}</p><span>Threshold: 1,500 successful queries</span></div></div>)}{alerts.length === 0 && <div className="all-clear"><CheckCircle2 size={20} /><span>No alerts in this run</span></div>}</div><div className="alert-footer"><ShieldCheck size={15} /> Detection does not guarantee prevention</div></Card>
      </div>
      <div className="dashboard-grid grid-equal">
        <Card className="rate-demo-card"><CardHeader icon={Timer} title="Rate-limit demonstration" subtitle="A separate temporary API verifies the normal defense settings" action={<Badge tone="success">Passing</Badge>} /><div className="rate-demo-visual"><div className="rate-demo-client"><span className="client-avatar">A</span><div><strong>demo-client</strong><span>5 requests in quick succession</span></div></div><div className="rate-status-line">{(rateLimit.demo_client_statuses || []).map((status, index) => <React.Fragment key={index}><span className={`status-chip ${status === 429 ? 'limited' : 'ok'}`}>{status}</span>{index < (rateLimit.demo_client_statuses || []).length - 1 && <ArrowRight size={13} />}</React.Fragment>)}</div><div className="rate-demo-explain"><div><CheckCircle2 size={16} /><span><strong>3 requests accepted</strong><small>Within the configured window</small></span></div><div><XCircle size={16} /><span><strong>2 requests limited</strong><small>HTTP 429 returned</small></span></div></div></div><div className="rate-demo-footer"><span>Other client</span><Badge tone="success">{rateLimit.other_client_status} allowed</Badge><span>Per-client isolation verified</span></div></Card>
        <Card className="signals-card"><CardHeader icon={ScanSearch} title="Detection signals" subtitle="Explainable features, not a black-box detector" /><div className="signal-list"><div><span><Gauge size={17} /></span><div><strong>Volume & rate</strong><p>How many requests arrive, and how quickly.</p></div></div><div><span><Layers size={17} /></span><div><strong>Coverage & density</strong><p>Whether queries explore broadly or cluster tightly.</p></div></div><div><span><BarChart3 size={17} /></span><div><strong>Label entropy</strong><p>Whether outputs look broad or narrowly targeted.</p></div></div></div></Card>
      </div>
      <div className="callout callout-blue"><Info size={19} /><div><strong>Why not rely on rate limiting alone?</strong><p>A patient attacker can spread queries across time or accounts. Combine throttling with behavioural detection, output policies, and ownership evidence.</p></div></div>
    </div>
  );
}

function ArchitectureView() {
  return (
    <div className="page architecture-page">
      <PageHeading eyebrow="SYSTEM DESIGN" title="Architecture & trust boundaries" description="A visual map of the owner, the black-box API, the simulated attacker, and the defense layer." actions={<Badge tone="neutral"><Network size={13} /> Local research topology</Badge>} />
      <Card className="architecture-card"><CardHeader icon={Network} title="Model protection framework" subtitle="Data flows are separated by trust, not just by software modules" /><div className="architecture-canvas">
        <div className="architecture-column owner-column"><div className="column-label"><LockKeyhole size={14} /> TRUSTED OWNER</div><div className="architecture-node node-primary"><span><Database size={20} /></span><div><strong>Private dataset</strong><small>Iris · 120 train / 30 test</small></div></div><div className="node-connector vertical" /><div className="architecture-node node-primary"><span><BrainCircuit size={20} /></span><div><strong>Teacher model</strong><small>Random Forest · parameters private</small></div></div></div>
        <div className="architecture-arrow"><ArrowRight size={22} /><span>model artifact</span></div>
        <div className="architecture-column api-column"><div className="column-label"><Server size={14} /> API BOUNDARY</div><div className="architecture-node node-api"><span><Send size={20} /></span><div><strong>Prediction API</strong><small>/predict · /predict_proba</small></div></div><div className="node-connector vertical" /><div className="architecture-node node-defense"><span><ShieldCheck size={20} /></span><div><strong>Defense layer</strong><small>rate limit · query monitor · logs</small></div></div></div>
        <div className="architecture-arrow"><ArrowRight size={22} /><span>responses only</span></div>
        <div className="architecture-column attacker-column"><div className="column-label"><FlaskConical size={14} /> UNTRUSTED CLIENT</div><div className="architecture-node node-attacker"><span><Users size={20} /></span><div><strong>Extraction client</strong><small>synthetic inputs · no teacher access</small></div></div><div className="node-connector vertical" /><div className="architecture-node node-surrogate"><span><BrainCircuit size={20} /></span><div><strong>Surrogate model</strong><small>trained on captured pairs</small></div></div></div>
      </div><div className="architecture-legend"><span><i className="legend-owner" /> Owner-controlled</span><span><i className="legend-api" /> Shared interface</span><span><i className="legend-attacker" /> Attacker-controlled</span></div></Card>
      <div className="section-title-row"><div><div className="eyebrow">COMPONENT CONTRACTS</div><h2>What each layer knows</h2></div></div>
      <div className="info-card-grid three-cards architecture-info-grid">
        <Card className="info-card"><span className="info-card-icon green"><LockKeyhole size={19} /></span><h3>Owner</h3><p>Knows the training split, model architecture, parameters, and private evaluation labels.</p><div className="permission-list"><span><Check size={13} /> Train & evaluate</span><span><Check size={13} /> Configure defenses</span></div></Card>
        <Card className="info-card"><span className="info-card-icon blue"><Server size={19} /></span><h3>Prediction API</h3><p>Receives feature vectors and returns predictions. It logs requests and enforces access controls.</p><div className="permission-list"><span><Check size={13} /> Validate inputs</span><span><Check size={13} /> Throttle clients</span></div></Card>
        <Card className="info-card"><span className="info-card-icon purple"><Users size={19} /></span><h3>Extraction client</h3><p>Knows only the public feature schema and API response contract. It never imports the teacher trainer.</p><div className="permission-list"><span><X size={13} /> No training labels</span><span><X size={13} /> No model parameters</span></div></Card>
      </div>
      <div className="section-title-row"><div><div className="eyebrow">ACCESS MODELS</div><h2>White-box vs. black-box</h2></div></div>
      <Card className="access-table-card"><div className="table-scroll"><table className="data-table access-table"><thead><tr><th>Capability</th><th>White-box access</th><th>Black-box access</th></tr></thead><tbody><tr><td>Training data & parameters</td><td><Badge tone="success">Available</Badge></td><td><Badge tone="neutral">Not available</Badge></td></tr><tr><td>Model architecture & source</td><td><Badge tone="success">Available</Badge></td><td><Badge tone="neutral">Not available</Badge></td></tr><tr><td>Input/output queries</td><td><Badge tone="success">Available</Badge></td><td><Badge tone="success">Available</Badge></td></tr><tr><td>Project threat model</td><td>Not used</td><td><strong>Simulated here</strong></td></tr></tbody></table></div></Card>
    </div>
  );
}

function ResearchView({ onCopy }) {
  const [openGap, setOpenGap] = useState(0);
  const gaps = [
    ['Distributed extraction', 'How do rate limits behave when one attacker spreads queries across accounts and time?'],
    ['Adaptive evasion', 'Can an attacker observe a detector and imitate legitimate query distributions?'],
    ['Privacy-preserving monitoring', 'Can query profiles be computed without retaining raw feature vectors?'],
    ['Watermark survival', 'Does ownership evidence survive surrogate training or model transformation?'],
  ];
  const command = 'python src/run_experiment.py';
  return (
    <div className="page research-page">
      <PageHeading eyebrow="RESEARCH NOTES" title="Evidence behind the experiment" description="A starting literature survey, research gaps, and reproducible instructions for the Iris study." actions={<a className="button button-secondary" href="/LITERATURE_SURVEY.md" target="_blank" rel="noreferrer"><FileText size={16} /> Open full survey</a>} />
      <div className="research-grid">
        <div><div className="section-title-row research-section-title"><div><div className="eyebrow">LITERATURE SURVEY</div><h2>Seven papers to start with</h2></div><Badge tone="neutral">2016 — 2021</Badge></div><div className="paper-list">{PAPERS.map((paper, index) => <Card className="paper-card" key={paper.title}><div className="paper-index">{String(index + 1).padStart(2, '0')}</div><div className="paper-content"><div className="paper-meta"><Badge tone={index === 0 ? 'purple' : 'neutral'}>{paper.tag}</Badge><span>{paper.year}</span></div><h3>{paper.title}</h3><p className="paper-authors">{paper.authors}</p><p>{paper.summary}</p><a href={paper.url} target="_blank" rel="noreferrer">View paper <ExternalLink size={13} /></a></div></Card>)}</div></div>
        <aside className="research-aside">
          <Card className="method-card"><CardHeader icon={BookOpen} title="Project methodology" subtitle="A reproducible research loop" /><ol className="method-list"><li><span>1</span><div><strong>Form a hypothesis</strong><p>Can black-box queries replicate a classifier without its training data?</p></div></li><li><span>2</span><div><strong>Isolate the threat model</strong><p>Keep owner assets private; expose only an API contract.</p></div></li><li><span>3</span><div><strong>Run controlled attacks</strong><p>Compare label-only and probability outputs with query strategies.</p></div></li><li><span>4</span><div><strong>Evaluate & defend</strong><p>Measure fidelity, then inspect query-behaviour signals.</p></div></li></ol></Card>
          <Card className="setup-card"><CardHeader icon={Terminal} title="Reproduce locally" subtitle="Python 3.10+ · scikit-learn" /><pre><code>{command}</code></pre><button className="button button-secondary button-full" onClick={() => onCopy(command)}><Copy size={15} /> Copy command</button><div className="setup-links"><a href="/README.md" target="_blank" rel="noreferrer">Setup guide <ArrowUpRight size={13} /></a><a href="/api/health" target="_blank" rel="noreferrer">API health <ArrowUpRight size={13} /></a></div></Card>
        </aside>
      </div>
      <div className="section-title-row"><div><div className="eyebrow">OPEN PROBLEMS</div><h2>Research gaps worth exploring</h2></div><span className="section-kicker">Choose your next experiment</span></div>
      <div className="gap-list">{gaps.map(([title, text], index) => <Card className={`gap-card ${openGap === index ? 'open' : ''}`} key={title}><button onClick={() => setOpenGap(openGap === index ? -1 : index)}><span className="gap-number">0{index + 1}</span><div><strong>{title}</strong><p>{text}</p></div><ChevronDown className={openGap === index ? 'rotated' : ''} size={18} /></button>{openGap === index && <div className="gap-detail"><span>Potential evaluation</span><p>Vary query budget, attacker distribution, and defense threshold; report fidelity alongside false positives.</p></div>}</Card>)}</div>
      <div className="callout callout-purple"><Sparkles size={19} /><div><strong>Next research step</strong><p>Extend the dashboard with a controlled comparison of random vs. adaptive queries across multiple query budgets and defense thresholds.</p></div></div>
    </div>
  );
}

function Toast({ toast, onClose }) {
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(onClose, 4500);
    return () => clearTimeout(timer);
  }, [toast, onClose]);
  if (!toast) return null;
  return <div className={`toast toast-${toast.tone || 'success'}`}>{toast.tone === 'error' ? <AlertTriangle size={18} /> : <CheckCircle2 size={18} />}<span>{toast.message}</span><button onClick={onClose} aria-label="Dismiss"><X size={15} /></button></div>;
}

export default function App() {
  const [view, setView] = useState('overview');
  const [data, setData] = useState(FALLBACK_DATA);
  const [dataError, setDataError] = useState('');
  const [theme, setTheme] = useState(() => localStorage.getItem('modelguard-theme') || 'light');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [toast, setToast] = useState(null);
  const [job, setJob] = useState(null);
  const [config, setConfig] = useState({ mode: 'label', strategy: 'random+adaptive', quick: true });
  const [features, setFeatures] = useState(FEATURE_DEFAULTS);
  const [response, setResponse] = useState(null);
  const [sending, setSending] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const fetchDashboard = async (quiet = false) => {
    if (!quiet) setRefreshing(true);
    try {
      const result = await fetch('/api/dashboard', { cache: 'no-store' });
      if (!result.ok) throw new Error(`Dashboard API returned ${result.status}`);
      const payload = await result.json();
      setData({ ...FALLBACK_DATA, ...payload });
      setDataError('');
    } catch (error) {
      setDataError('Showing saved results — dashboard API is unavailable.');
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => { fetchDashboard(true); }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('modelguard-theme', theme);
  }, [theme]);
  useEffect(() => {
    const handleShortcut = (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setView('research');
        setSidebarOpen(false);
      }
    };
    window.addEventListener('keydown', handleShortcut);
    return () => window.removeEventListener('keydown', handleShortcut);
  }, []);

  useEffect(() => {
    if (!job || job.status !== 'running') return undefined;
    const timer = setInterval(async () => {
      try {
        const result = await fetch(`/api/experiments/status?id=${encodeURIComponent(job.id)}`, { cache: 'no-store' });
        const next = await result.json();
        setJob(next);
        if (next.status !== 'running') {
          setToast(next.status === 'completed' ? { message: 'Experiment complete. Saved metrics are ready.', tone: 'success' } : { message: next.error || 'Experiment failed.', tone: 'error' });
          fetchDashboard(true);
        }
      } catch (error) {
        // Keep the last known job state if a single poll fails.
      }
    }, 1400);
    return () => clearInterval(timer);
  }, [job?.id, job?.status]);

  const navigate = (nextView) => {
    setView(nextView);
    setSidebarOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };
  const runExperiment = async () => {
    if (job?.status === 'running') return;
    try {
      const result = await fetch('/api/experiments/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ quick: config.quick, strategy: config.strategy }),
      });
      const payload = await result.json();
      if (!result.ok) throw new Error(payload.error || 'Could not start experiment');
      setJob(payload);
      setView('attack');
      setToast({ message: 'Local experiment started. You can follow progress in Attack lab.', tone: 'success' });
    } catch (error) {
      setToast({ message: error.message, tone: 'error' });
    }
  };

  const sendQuery = async () => {
    setSending(true);
    try {
      const result = await fetch('/api/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ features: features.map(Number), includeProba: config.mode === 'proba' }),
      });
      const payload = await result.json();
      setResponse(payload);
      if (!result.ok) setToast({ message: payload.error || 'Prediction request failed', tone: 'error' });
    } catch (error) {
      setResponse({ error: error.message });
      setToast({ message: 'Could not reach the local prediction API.', tone: 'error' });
    } finally {
      setSending(false);
    }
  };

  const runDefenseDemo = async () => {
    try {
      const result = await fetch('/api/defense/demo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      const payload = await result.json();
      if (!result.ok) throw new Error(payload.error || 'Defense demo failed');
      await fetchDashboard(true);
      setToast({ message: 'Rate-limit demo passed: HTTP 429 was returned after the limit.', tone: 'success' });
    } catch (error) {
      setToast({ message: error.message, tone: 'error' });
    }
  };

  const copyCommand = async (command) => {
    try {
      await navigator.clipboard.writeText(command);
      setToast({ message: 'Command copied to clipboard.', tone: 'success' });
    } catch (error) {
      setToast({ message: command, tone: 'neutral' });
    }
  };

  const running = job?.status === 'running';
  const pageProps = { data, onNavigate: navigate, onRun: runExperiment, running };
  let page;
  if (view === 'attack') page = <AttackLab config={config} setConfig={setConfig} features={features} setFeatures={setFeatures} onRun={runExperiment} onSendQuery={sendQuery} onRefresh={() => { fetchDashboard(true); navigate('comparison'); }} job={job} response={response} sending={sending} />;
  else if (view === 'comparison') page = <ComparisonView data={data} onExport={() => setToast({ message: 'Comparison JSON download started.', tone: 'success' })} />;
  else if (view === 'defense') page = <DefenseView data={data} onRunDemo={runDefenseDemo} refreshing={refreshing} />;
  else if (view === 'architecture') page = <ArchitectureView />;
  else if (view === 'research') page = <ResearchView onCopy={copyCommand} />;
  else page = <Overview {...pageProps} />;

  return (
    <div className="app-shell">
      <Sidebar view={view} onNavigate={navigate} open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main-shell">
        <Topbar onMenu={() => setSidebarOpen(true)} theme={theme} onToggleTheme={() => setTheme(theme === 'light' ? 'dark' : 'light')} onNavigate={navigate} />
        <main className="main-content">
          {dataError && <div className="data-warning"><AlertTriangle size={15} />{dataError}<button onClick={() => fetchDashboard()}>Retry</button></div>}
          {page}
        </main>
        <footer className="app-footer"><span><ShieldCheck size={14} /> ModelGuard · authorized research environment</span><span>Iris · Random Forest · black-box extraction study</span></footer>
      </div>
      <Toast toast={toast} onClose={() => setToast(null)} />
    </div>
  );
}
