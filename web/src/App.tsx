import { useCallback, useEffect, useRef, useState } from "react";
import { api, type JobSummary, type WorkspacesResponse } from "./api";
import { DatasetPanel } from "./DatasetPanel";
import { FolderPickerModal } from "./FolderPickerModal";
import {
  IconCheck,
  IconChevronDown,
  IconChevronRight,
  IconChevronUp,
  IconCopy,
  IconDownload,
  IconFile,
  IconFolder,
  IconLock,
  IconPlay,
  IconPlus,
  IconRefresh,
  IconSliders,
  IconStop,
  IconTerminal,
  IconUnlock,
  IconX,
} from "./Icons";
import { MarkdownPreview } from "./MarkdownPreview";

type ViewMode = "home" | "settings" | "skill";
type SkillTab = "overview" | "dataset" | "gate2" | "artifacts";
type QuickFilter = "all" | "pending_gate" | "running" | "tampered";

interface RouteState {
  view: ViewMode;
  wsId: string;
  skillId: string;
  tab: SkillTab;
}

const VALID_TABS: SkillTab[] = ["overview", "dataset", "gate2", "artifacts"];

function parseHashRoute(hash: string): RouteState {
  const clean = hash.replace(/^#\/?/, "").trim();
  const parts = clean.split("/").filter(Boolean).map(decodeURIComponent);
  if (parts[0] === "workspaces" && parts[1]) {
    if (parts[2] === "settings") {
      return { view: "settings", wsId: parts[1], skillId: "", tab: "overview" };
    }
    if (parts[2] === "skills" && parts[3]) {
      const t = VALID_TABS.includes(parts[4] as SkillTab) ? (parts[4] as SkillTab) : "overview";
      return { view: "skill", wsId: parts[1], skillId: parts[3], tab: t };
    }
  }
  return { view: "home", wsId: "", skillId: "", tab: "overview" };
}

function buildHashRoute(r: RouteState): string {
  if (r.view === "settings" && r.wsId) {
    return `#/workspaces/${encodeURIComponent(r.wsId)}/settings`;
  }
  if (r.view === "skill" && r.wsId && r.skillId) {
    return `#/workspaces/${encodeURIComponent(r.wsId)}/skills/${encodeURIComponent(r.skillId)}/${r.tab}`;
  }
  return "#/";
}

function defaultTabForStage(stage: string): SkillTab {
  if (stage === "uninitialized" || stage === "drafted") return "dataset";
  if (stage === "accepted" || stage === "adopted" || stage === "delivered") return "gate2";
  return "overview";
}

const STAGE_LABELS: Record<string, string> = {
  uninitialized: "未初始化",
  drafted: "待门禁 1",
  dataset_locked: "题集已锁",
  baselined: "已建基线",
  candidate_ready: "候选就绪",
  dev_checked: "已单测",
  dev_verified: "已复核",
  frozen: "已冻结",
  holdout_done: "终验完成",
  accepted: "待门禁 2",
  adopted: "已采用",
  rejected: "已退回",
  delivered: "已交付",
  inconsistent: "状态冲突",
};

const STAGE_ORDER = [
  { key: "uninitialized", label: "初始化", stages: ["uninitialized"] },
  { key: "drafted", label: "出题验题", stages: ["drafted"] },
  { key: "locked", label: "门禁 1", stages: ["dataset_locked"] },
  { key: "baselined", label: "基线", stages: ["baselined"] },
  { key: "dev", label: "开发迭代", stages: ["candidate_ready", "dev_checked", "dev_verified", "rejected"] },
  { key: "frozen", label: "冻结定稿", stages: ["frozen"] },
  { key: "holdout", label: "留出终验", stages: ["holdout_done", "accepted"] },
  { key: "delivered", label: "门禁 2 交付", stages: ["adopted", "delivered"] },
];

function stageIndex(stage: string): number {
  const idx = STAGE_ORDER.findIndex((s) => s.stages.includes(stage));
  return idx >= 0 ? idx : 0;
}

function stageTone(stage: string): string {
  if (["delivered", "adopted", "dev_verified", "dataset_locked"].includes(stage)) return "green";
  if (["accepted", "drafted"].includes(stage)) return "amber";
  if (["rejected"].includes(stage)) return "orange";
  if (["inconsistent"].includes(stage)) return "red";
  if (["uninitialized"].includes(stage)) return "gray";
  return "blue";
}

const GROUP_LABELS: Record<string, string> = {
  datasets: "题集 (datasets)",
  state: "状态 (state)",
  releases: "冻结版本 (releases)",
  deliveries: "交付包 (deliveries)",
  candidates: "候选版本 (candidates)",
  runs: "运行记录 (runs)",
  exports: "审阅包 (exports)",
};

const CONFIG_GROUP_LABELS: Record<string, string> = {
  pack: "工作区基本配置 (pack)",
  goal: "优化目标与阈值 (goal)",
  upstream: "上游技能源 (upstream)",
  image: "容器镜像与只读边界 (image)",
  subject: "被测载体与模型 (subject)",
  meta_llm: "反思与裁判元模型 (meta_llm)",
  executor: "执行环境与密钥 (executor)",
  layout: "受控资产布局 (layout)",
  trigger: "触发评测工作区 (trigger)",
};

interface ArtifactFileItem {
  group: string;
  path: string;
  rel?: string;
  name: string;
  size: number;
}

interface TreeNode {
  key: string;
  name: string;
  isDir: boolean;
  children: TreeNode[];
  file?: ArtifactFileItem;
  fileCount: number;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function shortenPath(rawPath: string): string {
  const norm = (rawPath || "").replace(/\\/g, "/");
  const wsMatch = norm.match(/(workspaces\/[^/]+(?:\/.*)?)$/);
  if (wsMatch) return wsMatch[1];
  const parts = norm.split("/").filter(Boolean);
  if (parts.length <= 2) return norm;
  return `…/${parts.slice(-2).join("/")}`;
}

function compactNextCmd(cmd: string): string {
  if (!cmd) return "—";
  return cmd
    .replace(/--workspace\s+(?:"[^"]+"|'[^']+'|\S+)/g, (m) => {
      const val = m.replace(/^--workspace\s+/, "").replace(/^["']|["']$/g, "");
      return `--workspace ${shortenPath(val)}`;
    })
    .replace(/^skill-rsi\s+/, "");
}

function formatConfigValue(val: unknown): string {
  if (val === null || val === undefined || val === "") return "—";
  if (Array.isArray(val)) return val.length ? val.join(", ") : "[]";
  if (typeof val === "object") return JSON.stringify(val);
  return String(val);
}

function renderColorizedDiff(unified: string) {
  if (!unified.trim()) {
    return <div style={{ padding: "12px 14px", color: "var(--text-muted)", fontSize: 12 }}>（与原版无文本差异）</div>;
  }
  return (
    <div className="diff-view">
      {unified.split("\n").map((line, i) => {
        const cls = line.startsWith("@@")
          ? "hunk"
          : line.startsWith("+") && !line.startsWith("+++")
            ? "add"
            : line.startsWith("-") && !line.startsWith("---")
              ? "del"
              : "ctx";
        return (
          <div key={i} className={`diff-line ${cls}`}>
            {line || " "}
          </div>
        );
      })}
    </div>
  );
}

function downloadTextFile(filename: string, content: string) {
  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function buildArtifactTree(files: ArtifactFileItem[], query: string): TreeNode[] {
  const q = query.trim().toLowerCase();
  const filtered = q
    ? files.filter((f) => f.path.toLowerCase().includes(q) || f.name.toLowerCase().includes(q))
    : files;

  const groupMap = new Map<string, Map<string, any>>();
  for (const f of filtered) {
    if (!groupMap.has(f.group)) groupMap.set(f.group, new Map());
    const rootChildren = groupMap.get(f.group)!;
    const rel = (f.rel || f.name).replace(/^\/+/, "");
    const parts = rel.split("/").filter(Boolean);
    let cursor = rootChildren;
    for (let i = 0; i < parts.length; i++) {
      const part = parts[i];
      const isLast = i === parts.length - 1;
      if (isLast) {
        cursor.set(`file:${part}:${f.path}`, { isDir: false, name: part, file: f });
      } else {
        const dirKey = `dir:${part}`;
        if (!cursor.has(dirKey)) {
          cursor.set(dirKey, { isDir: true, name: part, map: new Map() });
        }
        cursor = cursor.get(dirKey).map;
      }
    }
  }

  function mapToNodes(m: Map<string, any>, prefix: string): TreeNode[] {
    const dirs: TreeNode[] = [];
    const leafs: TreeNode[] = [];
    for (const [, entry] of m.entries()) {
      if (entry.isDir) {
        const key = `${prefix}/${entry.name}`;
        const children = mapToNodes(entry.map, key);
        const fileCount = children.reduce((acc, c) => acc + c.fileCount, 0);
        dirs.push({ key, name: entry.name, isDir: true, children, fileCount });
      } else {
        leafs.push({
          key: entry.file.path,
          name: entry.name,
          isDir: false,
          children: [],
          file: entry.file,
          fileCount: 1,
        });
      }
    }
    dirs.sort((a, b) => a.name.localeCompare(b.name));
    leafs.sort((a, b) => a.name.localeCompare(b.name));
    return [...dirs, ...leafs];
  }

  const order = ["datasets", "state", "releases", "deliveries", "candidates", "runs", "exports"];
  const groups = Array.from(groupMap.keys()).sort((a, b) => {
    const ia = order.indexOf(a);
    const ib = order.indexOf(b);
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
  });

  return groups.map((g) => {
    const children = mapToNodes(groupMap.get(g)!, g);
    const fileCount = children.reduce((acc, c) => acc + c.fileCount, 0);
    return {
      key: g,
      name: GROUP_LABELS[g] || g,
      isDir: true,
      children,
      fileCount,
    };
  });
}

function collectDirKeys(nodes: TreeNode[], maxDepth = Infinity, depth = 0): string[] {
  const keys: string[] = [];
  for (const n of nodes) {
    if (n.isDir && depth < maxDepth) {
      keys.push(n.key);
      keys.push(...collectDirKeys(n.children, maxDepth, depth + 1));
    }
  }
  return keys;
}

export default function App() {
  const [route, setRoute] = useState<RouteState>(() => parseHashRoute(window.location.hash));
  const { view, wsId, skillId, tab } = route;

  const navigate = useCallback((next: RouteState) => {
    const targetHash = buildHashRoute(next);
    if (window.location.hash !== targetHash) {
      window.location.hash = targetHash;
    }
    setRoute(next);
  }, []);

  useEffect(() => {
    function onHashChange() {
      setRoute(parseHashRoute(window.location.hash));
    }
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const [overview, setOverview] = useState<WorkspacesResponse | null>(null);
  const [wsConfig, setWsConfig] = useState<any>(null);
  const [skillDetail, setSkillDetail] = useState<any>(null);
  const [datasetInfo, setDatasetInfo] = useState<any>(null);
  const [gate2Info, setGate2Info] = useState<any>(null);
  const [artifactFiles, setArtifactFiles] = useState<ArtifactFileItem[]>([]);
  const [artifactQuery, setArtifactQuery] = useState("");
  const [expandedDirs, setExpandedDirs] = useState<Set<string>>(
    new Set(["datasets", "state", "releases", "deliveries", "candidates", "runs", "exports"])
  );
  const [selectedArtifact, setSelectedArtifact] = useState("");
  const [artifactPreview, setArtifactPreview] = useState<any>(null);
  const [artifactMdMode, setArtifactMdMode] = useState<"preview" | "raw">("preview");
  const [reportMdMode, setReportMdMode] = useState<"preview" | "raw">("preview");

  // Draggable split pane for artifacts browser
  const [artLeftWidth, setArtLeftWidth] = useState(300);
  const artDraggingRef = useRef(false);

  useEffect(() => {
    function onMove(e: MouseEvent) {
      if (!artDraggingRef.current) return;
      setArtLeftWidth((prev) => Math.max(220, Math.min(540, prev + e.movementX)));
    }
    function onUp() {
      artDraggingRef.current = false;
    }
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
  }, []);

  const [filterWs, setFilterWs] = useState("all");
  const [quickFilter, setQuickFilter] = useState<QuickFilter>("all");
  const [filterQuery, setFilterQuery] = useState("");
  const [collapsedWs, setCollapsedWs] = useState<Set<string>>(new Set());
  const [advancedOpen, setAdvancedOpen] = useState(false);

  // Toast notification (non-layout-shifting)
  const [toast, setToast] = useState<{ text: string; kind: "info" | "error" } | null>(null);
  const toastTimerRef = useRef<number | null>(null);
  const notify = useCallback((text: string, kind: "info" | "error" = "info") => {
    setToast({ text, kind });
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToast(null), 3800);
  }, []);

  // Run Parameter Modal
  const [runParamModal, setRunParamModal] = useState<{
    command: string;
    maxRounds: string;
    attempts: string;
    maxCostUsd: string;
    noJudge: boolean;
  } | null>(null);

  // Workspace management modals
  const [showInitModal, setShowInitModal] = useState(false);
  const [initName, setInitName] = useState("");
  const [initOutDir, setInitOutDir] = useState("");
  const [initUpstream, setInitUpstream] = useState("");
  const [initBaseImage, setInitBaseImage] = useState("skill-rsi-base:latest");
  const [initAgent, setInitAgent] = useState("opencode");
  const [initModel, setInitModel] = useState("");
  const [initDesc, setInitDesc] = useState("");
  const [initSubmitting, setInitSubmitting] = useState(false);

  const [showAddModal, setShowAddModal] = useState(false);
  const [addPath, setAddPath] = useState("");
  const [folderPicker, setFolderPicker] = useState<{
    title: string;
    initialDir: string;
    highlightPackToml?: boolean;
    onSelect: (p: string) => void;
  } | null>(null);

  const [deleteTarget, setDeleteTarget] = useState<{
    workspace_id: string;
    name: string;
    path: string;
    source: string;
  } | null>(null);
  const [deleteMode, setDeleteMode] = useState<"soft" | "hard">("soft");
  const [deleteConfirm, setDeleteConfirm] = useState("");
  const [showTrashModal, setShowTrashModal] = useState(false);

  // Gate 2 form & patch preview modal
  const [verdict, setVerdict] = useState<"adopt" | "reject" | "retest">("adopt");
  const [note, setNote] = useState("");
  const [ackReg, setAckReg] = useState(false);
  const [nextRound, setNextRound] = useState(false);
  const [autoDeliver, setAutoDeliver] = useState(true);
  const [showPatchModal, setShowPatchModal] = useState(false);
  const [reportExpanded, setReportExpanded] = useState(false);

  // Live SSE Job Drawer + Recent Jobs selector
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [activeJob, setActiveJob] = useState<JobSummary | null>(null);
  const [recentJobs, setRecentJobs] = useState<JobSummary[]>([]);
  const [logLines, setLogLines] = useState<string[]>([]);
  const esRef = useRef<EventSource | null>(null);
  const attachedJobIdRef = useRef<string>("");
  const logBodyRef = useRef<HTMLDivElement | null>(null);

  const loadOverview = useCallback(async () => {
    try {
      const data = await api.workspaces();
      setOverview(data);
    } catch (e: any) {
      notify(e?.message || "加载工作区总览失败", "error");
    }
  }, [notify]);

  const attachJobStream = useCallback(
    (job: JobSummary, autoOpen = true) => {
      if (attachedJobIdRef.current === job.job_id && esRef.current) return;
      if (esRef.current) esRef.current.close();
      attachedJobIdRef.current = job.job_id;
      setActiveJob(job);
      if (autoOpen) setDrawerOpen(true);
      setLogLines([`[UI] 连接任务日志 ${job.job_id} (${job.command})`]);
      const es = new EventSource(`/api/jobs/${encodeURIComponent(job.job_id)}/events`);
      esRef.current = es;
      es.addEventListener("log", (ev: MessageEvent) => {
        try {
          const d = JSON.parse(ev.data);
          setLogLines((prev) => [...prev.slice(-4999), d.line]);
        } catch {
          // ignore
        }
      });
      es.addEventListener("done", (ev: MessageEvent) => {
        try {
          const d = JSON.parse(ev.data);
          setActiveJob((prev) => (prev ? { ...prev, status: d.status, exit_code: d.exit_code } : prev));
          setLogLines((prev) => [...prev, `[UI] 任务结束：status=${d.status}, exit_code=${d.exit_code}`]);
        } catch {
          // ignore
        }
        es.close();
        esRef.current = null;
        loadCurrentViewRef.current();
      });
    },
    []
  );

  const loadCurrentView = useCallback(async () => {
    await loadOverview();
    try {
      const jobsRes = await api.listJobs(wsId, view === "skill" ? skillId : "");
      setRecentJobs(jobsRes.jobs.slice(0, 12));
    } catch {
      // ignore
    }

    if (view === "settings" && wsId) {
      try {
        setWsConfig(await api.workspaceConfig(wsId));
      } catch (e: any) {
        notify(e?.message || "加载工作区配置失败", "error");
      }
    } else if (view === "skill" && wsId && skillId) {
      try {
        const detail = await api.skillDetail(wsId, skillId);
        setSkillDetail(detail);
        setDatasetInfo(await api.datasetOverview(wsId, skillId));
        setGate2Info(await api.gate2Overview(wsId, skillId));
        if (tab === "artifacts") {
          const res = await api.artifactTree(wsId, skillId);
          setArtifactFiles(res.files);
        }
        // Auto-reconnect SSE if a UI job is currently running for this skill
        if (detail.lock_state?.state === "ui_job" && detail.lock_state?.job_id) {
          const runningJob = (detail.recent_jobs || []).find(
            (j: JobSummary) => j.job_id === detail.lock_state.job_id
          );
          if (runningJob) {
            attachJobStream(runningJob, false);
          }
        }
      } catch (e: any) {
        notify(e?.message || "加载技能详情失败", "error");
      }
    }
  }, [loadOverview, view, wsId, skillId, tab, notify, attachJobStream]);

  const loadCurrentViewRef = useRef(loadCurrentView);
  loadCurrentViewRef.current = loadCurrentView;

  useEffect(() => {
    loadCurrentView();
  }, [loadCurrentView]);

  useEffect(() => {
    if (skillDetail?.lock_state?.state !== "external_cli") return;
    const id = setInterval(() => loadCurrentView(), 3000);
    return () => clearInterval(id);
  }, [skillDetail?.lock_state?.state, loadCurrentView]);

  useEffect(() => {
    if (logBodyRef.current) {
      logBodyRef.current.scrollTop = logBodyRef.current.scrollHeight;
    }
  }, [logLines]);

  async function triggerSkillCommand(command: string, args: string[] = []) {
    try {
      const job = await api.startSkillJob(wsId, skillId, command, args);
      attachJobStream(job, true);
    } catch (e: any) {
      notify(e?.message || "启动命令失败", "error");
    }
  }

  async function triggerWorkspaceCommand(command: string) {
    try {
      const job = await api.startWorkspaceJob(wsId, command);
      attachJobStream(job, true);
    } catch (e: any) {
      notify(e?.message || "启动命令失败", "error");
    }
  }

  async function handleAbort() {
    if (!activeJob) return;
    try {
      await api.abortJob(activeJob.job_id);
      notify("已发送中止信号");
    } catch (e: any) {
      notify(e?.message || "中止任务失败", "error");
    }
  }

  async function handleSelectArtifact(relPath: string) {
    setSelectedArtifact(relPath);
    try {
      setArtifactPreview(await api.artifactContent(wsId, skillId, relPath));
    } catch (e: any) {
      notify(e?.message || "读取文件预览失败", "error");
    }
  }

  async function handleDecide() {
    try {
      const job = await api.decide(wsId, skillId, {
        verdict,
        version: gate2Info?.version || "",
        note,
        ack_regressions: ackReg,
        next_round: nextRound,
        no_deliver: !autoDeliver,
      });
      attachJobStream(job, true);
    } catch (e: any) {
      notify(e?.message || "提交裁决失败", "error");
    }
  }

  async function handleCopyText(text: string, label = "命令") {
    try {
      await navigator.clipboard.writeText(text);
      notify(`已复制${label}`);
    } catch {
      notify(`复制失败：${text}`, "error");
    }
  }

  async function handleInitWorkspace() {
    if (!initName.trim()) {
      notify("请填写工作区名称", "error");
      return;
    }
    setInitSubmitting(true);
    try {
      const roots = initUpstream
        .split(/[\n,]/)
        .map((s) => s.trim())
        .filter(Boolean);
      const res = await api.initWorkspace({
        name: initName.trim(),
        out_dir: initOutDir.trim(),
        upstream_roots: roots,
        base_image: initBaseImage.trim() || "skill-rsi-base:latest",
        agent: initAgent.trim() || "opencode",
        model: initModel.trim(),
        description: initDesc.trim(),
      });
      setShowInitModal(false);
      setInitName("");
      setInitOutDir("");
      setInitUpstream("");
      setInitModel("");
      setInitDesc("");
      notify(`已初始化工作区 ${res.workspace_id}`);
      await loadOverview();
    } catch (e: any) {
      notify(e?.message || "初始化工作区失败", "error");
    } finally {
      setInitSubmitting(false);
    }
  }

  function openFolderPicker(
    title: string,
    initialDir: string,
    onSelect: (chosen: string) => void,
    highlightPackToml = false
  ) {
    setFolderPicker({ title, initialDir, highlightPackToml, onSelect });
  }

  async function handleRegisterExternal() {
    if (!addPath.trim()) {
      notify("请选择包含 pack.toml 的本地目录", "error");
      return;
    }
    try {
      await api.registerWorkspace(addPath.trim());
      setShowAddModal(false);
      setAddPath("");
      notify("已添加外部工作区");
      await loadOverview();
    } catch (e: any) {
      notify(e?.message || "添加工作区失败", "error");
    }
  }

  function openDeleteModal(w: { workspace_id: string; name: string; path: string; source: string }) {
    setDeleteTarget(w);
    setDeleteMode("soft");
    setDeleteConfirm("");
  }

  async function handleDeleteWorkspace() {
    if (!deleteTarget) return;
    try {
      const res = await api.deleteWorkspace(deleteTarget.workspace_id, {
        mode: deleteMode,
        confirm_name: deleteConfirm.trim(),
      });
      const removedId = deleteTarget.workspace_id;
      setDeleteTarget(null);
      notify(
        res.deleted_files
          ? `已永久删除工作区 ${removedId}`
          : `已软删除工作区 ${removedId}（可在回收站恢复）`
      );
      if (wsId === removedId) {
        navigate({ view: "home", wsId: "", skillId: "", tab: "overview" });
      }
      await loadOverview();
    } catch (e: any) {
      notify(e?.message || "删除工作区失败", "error");
    }
  }

  async function handleRestoreWorkspace(path: string) {
    try {
      const res = await api.restoreWorkspace(path);
      notify(`已恢复工作区 ${res.name}`);
      await loadOverview();
    } catch (e: any) {
      notify(e?.message || "恢复工作区失败", "error");
    }
  }

  async function handlePurgeFromTrash(item: { name: string; path: string }) {
    const typed = window.prompt(`确认永久删除本地目录 ${item.path}？请输入目录名 ${item.name} 确认：`);
    if (typed === null) return;
    try {
      await api.purgeWorkspace(item.path, typed.trim());
      notify(`已彻底删除工作区 ${item.name}`);
      await loadOverview();
    } catch (e: any) {
      notify(e?.message || "彻底删除失败", "error");
    }
  }

  // Stage-aware primary action derivation (Fixes coordination mismatch!)
  function renderSmartPrimaryAction() {
    if (!skillDetail) return null;
    const stage: string = skillDetail.status.stage;
    const busy = skillDetail.lock_state.state !== "idle" || skillDetail.status.tampered;
    const rev = skillDetail.status.latest_cand !== "-" ? skillDetail.status.latest_cand : "";
    const ver = skillDetail.status.latest_release !== "-" ? skillDetail.status.latest_release : "";

    if (stage === "uninitialized") {
      return (
        <button className="btn primary" disabled={busy} onClick={() => triggerSkillCommand("prepare")}>
          <IconPlay /> 准备题集与探针 (prepare)
        </button>
      );
    }
    if (stage === "drafted") {
      if (tab !== "dataset") {
        return (
          <button
            className="btn primary"
            onClick={() => navigate({ view: "skill", wsId, skillId, tab: "dataset" })}
          >
            前往门禁 1 审题锁版
          </button>
        );
      }
      const reviewId = datasetInfo?.review?.review_id || "";
      return (
        <button
          className="btn primary"
          disabled={busy}
          onClick={() => triggerSkillCommand("dataset lock", reviewId ? ["--review", reviewId] : [])}
        >
          <IconLock /> 门禁 1：确认锁版
        </button>
      );
    }
    if (stage === "accepted") {
      if (tab !== "gate2") {
        return (
          <button
            className="btn primary"
            onClick={() => navigate({ view: "skill", wsId, skillId, tab: "gate2" })}
          >
            前往门禁 2 终验裁决
          </button>
        );
      }
      return null;
    }
    if (stage === "adopted") {
      return (
        <button
          className="btn primary"
          disabled={busy}
          onClick={() => triggerSkillCommand("release deliver", ver ? ["--version", ver] : [])}
        >
          <IconDownload /> 导出只读交付补丁
        </button>
      );
    }
    if (stage === "delivered") {
      return (
        <button
          className="btn"
          onClick={() => {
            if (tab !== "gate2") navigate({ view: "skill", wsId, skillId, tab: "gate2" });
            else setShowPatchModal(true);
          }}
        >
          查看交付补丁 ({ver || "v1"})
        </button>
      );
    }
    if (stage === "frozen" || stage === "holdout_done") {
      return (
        <button
          className="btn primary"
          disabled={busy}
          onClick={() => triggerSkillCommand("release ship", ver ? ["--version", ver] : [])}
        >
          <IconPlay /> 运行留出集终验 (release ship)
        </button>
      );
    }
    if (stage === "dev_verified" && rev) {
      return (
        <div style={{ display: "inline-flex", gap: 6 }}>
          <button
            className="btn"
            disabled={busy}
            onClick={() =>
              setRunParamModal({ command: "run", maxRounds: "4", attempts: "1", maxCostUsd: "", noJudge: false })
            }
          >
            <IconSliders /> 参数运行
          </button>
          <button className="btn primary" disabled={busy} onClick={() => triggerSkillCommand("run")}>
            <IconPlay /> 冻结并运行终验 (run)
          </button>
        </div>
      );
    }
    return (
      <div style={{ display: "inline-flex", gap: 6 }}>
        <button
          className="btn"
          disabled={busy}
          onClick={() =>
            setRunParamModal({ command: "run", maxRounds: "4", attempts: "1", maxCostUsd: "", noJudge: false })
          }
        >
          <IconSliders /> 参数
        </button>
        <button className="btn primary" disabled={busy} onClick={() => triggerSkillCommand("run")}>
          <IconPlay /> 运行自动闭环 (run)
        </button>
      </div>
    );
  }

  const workspaces = overview?.workspaces || [];
  const tamperedTotal = workspaces.reduce(
    (acc, w) => acc + w.skills.filter((s) => s.tampered).length,
    0
  );

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-left">
          <div className="brand" onClick={() => navigate({ view: "home", wsId: "", skillId: "", tab: "overview" })}>
            <span className="brand-mark">R</span>
            <span>skill-rsi</span>
          </div>
          <span className="topbar-sep">/</span>
          <nav className="breadcrumb">
            {view === "home" && <span className="current">工作区总览</span>}
            {view === "settings" && (
              <>
                <button onClick={() => navigate({ view: "home", wsId: "", skillId: "", tab: "overview" })}>
                  工作区总览
                </button>
                <span>/</span>
                <span className="current mono">{wsId}</span>
                <span>/</span>
                <span className="current">配置</span>
              </>
            )}
            {view === "skill" && (
              <>
                <button onClick={() => navigate({ view: "home", wsId: "", skillId: "", tab: "overview" })}>
                  工作区总览
                </button>
                <span>/</span>
                <button
                  className="mono"
                  onClick={() => navigate({ view: "settings", wsId, skillId: "", tab: "overview" })}
                >
                  {wsId}
                </button>
                <span>/</span>
                <span className="current mono">{skillId}</span>
              </>
            )}
          </nav>
        </div>
        <div className="topbar-right">
          <span className="status-inline">
            <span className={`dot ${overview?.summary.active_runs ? "blue" : "gray"}`} />
            运行中 {overview?.summary.active_runs ?? 0}
          </span>
          <button className="btn sm" onClick={() => loadCurrentView()} title="刷新状态">
            <IconRefresh /> 刷新
          </button>
        </div>
      </header>

      <div className="body-wrap">
        <aside className="sidebar">
          <div>
            <div className="nav-title">导航</div>
            <div
              className={`nav-item ${view === "home" ? "active" : ""}`}
              onClick={() => navigate({ view: "home", wsId: "", skillId: "", tab: "overview" })}
            >
              <span>全部工作区</span>
              <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                {overview?.summary.skills ?? 0}
              </span>
            </div>
          </div>
          <div>
            <div className="nav-title">项目与技能</div>
            {workspaces.map((ws) => (
              <div key={ws.workspace_id} style={{ marginBottom: 8 }}>
                <div className="nav-ws-hd">
                  <span className="mono">{ws.name}</span>
                  <button
                    onClick={() =>
                      navigate({ view: "settings", wsId: ws.workspace_id, skillId: "", tab: "overview" })
                    }
                  >
                    配置
                  </button>
                </div>
                {ws.skills.map((sk) => {
                  const active = view === "skill" && wsId === ws.workspace_id && skillId === sk.skill;
                  return (
                    <div
                      key={sk.skill}
                      className={`nav-skill ${active ? "active" : ""}`}
                      onClick={() =>
                        navigate({
                          view: "skill",
                          wsId: ws.workspace_id,
                          skillId: sk.skill,
                          tab: defaultTabForStage(sk.stage),
                        })
                      }
                    >
                      <span style={{ display: "flex", alignItems: "center", gap: 7, minWidth: 0 }}>
                        <span className={`dot ${sk.tampered ? "red" : stageTone(sk.stage)}`} />
                        <span className="mono" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {sk.skill}
                        </span>
                      </span>
                      <span className="mono" style={{ fontSize: 11, color: "var(--text-subtle)", flexShrink: 0 }}>
                        {sk.latest_release !== "-" ? sk.latest_release : sk.latest_cand !== "-" ? sk.latest_cand : ""}
                      </span>
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </aside>

        <div className="main-col">
          <main className="main-scroll">
            <div className="container">
              {view === "home" && (
                <>
                  <div className="page-header">
                    <div>
                      <h1 className="page-title">工作区与技能总览</h1>
                      <p className="page-subtitle">状态实时读取自工作区 pack.toml、state/*.json 与 workflow.lock</p>
                    </div>
                    <div className="header-actions">
                      <button className="btn" onClick={() => setShowTrashModal(true)}>
                        回收站 ({overview?.soft_deleted?.length ?? 0})
                      </button>
                      <button className="btn" onClick={() => setShowAddModal(true)}>
                        <IconFolder /> 添加工作区
                      </button>
                      <button className="btn primary" onClick={() => setShowInitModal(true)}>
                        <IconPlus /> 初始化工作区
                      </button>
                    </div>
                  </div>

                  {/* Stripe-style Unified Metric Band (Single cohesive white card, clickable filters) */}
                  <div className="metric-band">
                    <div
                      className={`metric-cell clickable ${quickFilter === "all" ? "active" : ""}`}
                      onClick={() => setQuickFilter("all")}
                    >
                      <div className="metric-label">
                        <span>受管技能</span>
                        <span className="dot gray" />
                      </div>
                      <div className="metric-value">
                        {overview?.summary.skills ?? 0}
                      </div>
                      <div className="metric-sub">分布于 {overview?.summary.workspaces ?? 0} 个工作区</div>
                    </div>

                    <div
                      className={`metric-cell clickable ${quickFilter === "pending_gate" ? "active" : ""}`}
                      onClick={() => setQuickFilter((f) => (f === "pending_gate" ? "all" : "pending_gate"))}
                    >
                      <div className="metric-label">
                        <span>待人工门禁</span>
                        <span className="dot amber" />
                      </div>
                      <div className="metric-value" style={{ color: (overview?.summary.pending_gates ?? 0) > 0 ? "var(--amber-fg)" : "var(--text)" }}>
                        {overview?.summary.pending_gates ?? 0}
                      </div>
                      <div className="metric-sub">审题锁版与终验裁决</div>
                    </div>

                    <div
                      className={`metric-cell clickable ${quickFilter === "running" ? "active" : ""}`}
                      onClick={() => setQuickFilter((f) => (f === "running" ? "all" : "running"))}
                    >
                      <div className="metric-label">
                        <span>运行中任务</span>
                        <span className="dot blue" />
                      </div>
                      <div className="metric-value" style={{ color: (overview?.summary.active_runs ?? 0) > 0 ? "var(--brand)" : "var(--text)" }}>
                        {overview?.summary.active_runs ?? 0}
                      </div>
                      <div className="metric-sub">UI 进程与外部 CLI</div>
                    </div>

                    <div
                      className={`metric-cell clickable ${quickFilter === "tampered" ? "active" : ""}`}
                      onClick={() => tamperedTotal > 0 && setQuickFilter((f) => (f === "tampered" ? "all" : "tampered"))}
                    >
                      <div className="metric-label">
                        <span>已交付技能</span>
                        <span className={`dot ${tamperedTotal > 0 ? "red" : "green"}`} />
                      </div>
                      <div className="metric-value" style={{ color: tamperedTotal > 0 ? "var(--red-fg)" : "var(--green-fg)" }}>
                        {tamperedTotal > 0
                          ? `${tamperedTotal} 锁异常`
                          : workspaces.reduce((acc, w) => acc + w.skills.filter((s) => s.stage === "delivered").length, 0)}
                      </div>
                      <div className="metric-sub">{tamperedTotal > 0 ? "点击排查哈希锁异常" : "只读补丁已安全导出"}</div>
                    </div>
                  </div>

                  {/* Vercel-style Filter & View Toolbar */}
                  <div className="toolbar-row">
                    <div className="toolbar-group">
                      <div className="filter-seg">
                        <button className={quickFilter === "all" ? "active" : ""} onClick={() => setQuickFilter("all")}>
                          全部
                        </button>
                        <button
                          className={quickFilter === "pending_gate" ? "active" : ""}
                          onClick={() => setQuickFilter("pending_gate")}
                        >
                          <span className="dot amber" /> 待门禁
                        </button>
                        <button
                          className={quickFilter === "running" ? "active" : ""}
                          onClick={() => setQuickFilter("running")}
                        >
                          <span className="dot blue" /> 运行中
                        </button>
                      </div>
                      <select className="ctrl" value={filterWs} onChange={(e) => setFilterWs(e.target.value)}>
                        <option value="all">全部工作区</option>
                        {workspaces.map((w) => (
                          <option key={w.workspace_id} value={w.workspace_id}>
                            {w.name}
                          </option>
                        ))}
                      </select>
                      <input
                        className="ctrl"
                        style={{ width: 210 }}
                        placeholder="搜索技能名称..."
                        value={filterQuery}
                        onChange={(e) => setFilterQuery(e.target.value)}
                      />
                    </div>
                    <div className="toolbar-group">
                      <button className="btn sm" onClick={() => setCollapsedWs(new Set())}>
                        全部展开
                      </button>
                      <button
                        className="btn sm"
                        onClick={() => setCollapsedWs(new Set(workspaces.map((w) => w.workspace_id)))}
                      >
                        全部收起
                      </button>
                    </div>
                  </div>

                  {workspaces
                    .filter((w) => filterWs === "all" || w.workspace_id === filterWs)
                    .map((w) => {
                      const filteredSkills = w.skills.filter((s) => {
                        if (filterQuery && !s.skill.toLowerCase().includes(filterQuery.toLowerCase())) return false;
                        if (quickFilter === "pending_gate" && !["drafted", "accepted"].includes(s.stage)) return false;
                        if (quickFilter === "running" && s.lock_state === "idle") return false;
                        if (quickFilter === "tampered" && !s.tampered) return false;
                        return true;
                      });
                      if ((filterQuery || quickFilter !== "all") && filteredSkills.length === 0) return null;

                      const isCollapsed = !filterQuery && quickFilter === "all" && collapsedWs.has(w.workspace_id);
                      const pendingCount = w.skills.filter((s) => s.stage === "drafted" || s.stage === "accepted").length;
                      const activeCount = w.skills.filter((s) => s.lock_state !== "idle").length;
                      const deliveredCount = w.skills.filter((s) => s.stage === "delivered").length;

                      const deliveredPct = w.skills.length ? Math.round((deliveredCount / w.skills.length) * 100) : 0;

                      return (
                        <div className="section ws-card" key={w.workspace_id}>
                          <div
                            className={`section-hd clickable ${isCollapsed ? "collapsed" : ""}`}
                            onClick={() =>
                              setCollapsedWs((prev) => {
                                const next = new Set(prev);
                                if (next.has(w.workspace_id)) next.delete(w.workspace_id);
                                else next.add(w.workspace_id);
                                return next;
                              })
                            }
                          >
                            <div className="ws-head-left">
                              <span className="ws-chevron">
                                {isCollapsed ? <IconChevronRight size={13} /> : <IconChevronDown size={13} />}
                              </span>
                              <div className="ws-title-stack">
                                <div className="ws-title-row">
                                  <span className="ws-title-name">{w.name}</span>
                                  <span className="badge gray mono">{w.skills.length} 技能</span>
                                  {pendingCount > 0 && <span className="badge amber">待门禁 {pendingCount}</span>}
                                  {activeCount > 0 && <span className="badge blue">运行中 {activeCount}</span>}
                                  {w.error && <span className="badge red">配置异常</span>}
                                </div>
                                <div className="ws-title-meta mono">
                                  {!w.error && w.agent ? <span>{w.agent} / {w.model || "—"}</span> : null}
                                  <span>·</span>
                                  <span title={w.path}>{shortenPath(w.path)}</span>
                                </div>
                              </div>

                              <div className="ws-progress-wrap" title={`已交付 ${deliveredCount}/${w.skills.length}`}>
                                <div className="ws-progress-bar">
                                  <div className="ws-progress-fill" style={{ width: `${deliveredPct}%` }} />
                                </div>
                                <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)", minWidth: 32, textAlign: "right" }}>
                                  {deliveredCount}/{w.skills.length}
                                </span>
                              </div>
                            </div>

                            <div
                              style={{ display: "inline-flex", gap: 6, flexShrink: 0 }}
                              onClick={(e) => e.stopPropagation()}
                            >
                              <button
                                className="btn sm"
                                onClick={() =>
                                  navigate({ view: "settings", wsId: w.workspace_id, skillId: "", tab: "overview" })
                                }
                              >
                                配置
                              </button>
                              <button className="btn danger sm" onClick={() => openDeleteModal(w)}>
                                删除
                              </button>
                            </div>
                          </div>

                          {!isCollapsed && (
                            <div className="section-bd p0">
                              {w.error ? (
                                <div style={{ padding: 14, color: "var(--red-fg)" }}>
                                  pack.toml 解析失败：{w.error}
                                </div>
                              ) : filteredSkills.length === 0 ? (
                                <div style={{ padding: 18, textAlign: "center", color: "var(--text-muted)" }}>
                                  当前工作区尚无技能。
                                </div>
                              ) : (
                                <table>
                                  <thead>
                                    <tr>
                                      <th>技能</th>
                                      <th>阶段</th>
                                      <th>题集锁</th>
                                      <th>候选 / 定稿</th>
                                      <th className="num">通过率</th>
                                      <th className="num">物理 Token</th>
                                      <th style={{ textAlign: "right" }}>下一步建议</th>
                                    </tr>
                                  </thead>
                                  <tbody>
                                    {filteredSkills.map((sk) => (
                                      <tr
                                        key={`${w.workspace_id}-${sk.skill}`}
                                        className="clickable"
                                        onClick={() =>
                                          navigate({
                                            view: "skill",
                                            wsId: w.workspace_id,
                                            skillId: sk.skill,
                                            tab: defaultTabForStage(sk.stage),
                                          })
                                        }
                                      >
                                        <td style={{ fontWeight: 600 }} className="mono">
                                          {sk.skill}
                                        </td>
                                        <td>
                                          <span className="status-inline" title={`stage: ${sk.stage}`}>
                                            <span className={`dot ${stageTone(sk.stage)}`} />
                                            <span>{STAGE_LABELS[sk.stage] || sk.stage}</span>
                                            {sk.lock_state !== "idle" && (
                                              <span className="badge blue" style={{ padding: "0 5px", fontSize: 10.5 }}>
                                                运行中
                                              </span>
                                            )}
                                          </span>
                                        </td>
                                        <td>
                                          <span
                                            className="status-inline"
                                            style={{
                                              color: sk.tampered
                                                ? "var(--red-fg)"
                                                : sk.locked
                                                  ? "var(--text-secondary)"
                                                  : "var(--text-muted)",
                                            }}
                                          >
                                            {sk.locked ? <IconLock size={12} /> : <IconUnlock size={12} />}
                                            {sk.tampered ? "被篡改" : sk.locked ? "已锁" : "未锁"}
                                          </span>
                                        </td>
                                        <td className="mono" style={{ color: "var(--text-secondary)" }}>
                                          {sk.latest_cand} / {sk.latest_release}
                                        </td>
                                        <td className="num">{sk.metrics_brief.pass_rate}</td>
                                        <td
                                          className="num"
                                          style={{
                                            color: sk.metrics_brief.token_delta.startsWith("-")
                                              ? "var(--green-fg)"
                                              : "var(--text-muted)",
                                            fontWeight: sk.metrics_brief.token_delta.startsWith("-") ? 600 : 400,
                                          }}
                                        >
                                          {sk.metrics_brief.token_delta}
                                        </td>
                                        <td style={{ textAlign: "right" }}>
                                          <span className="cmd-chip" title={sk.next_cmd}>
                                            {compactNextCmd(sk.next_cmd)}
                                          </span>
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                </>
              )}

              {view === "settings" && wsConfig && (() => {
                const grouped = new Map<string, any[]>();
                for (const it of wsConfig.effective?.items || []) {
                  const prefix = String(it.key || "").split(".")[0] || "other";
                  if (!grouped.has(prefix)) grouped.set(prefix, []);
                  grouped.get(prefix)!.push(it);
                }
                return (
                  <>
                    <div className="page-header">
                      <div>
                        <h1 className="page-title mono">{wsConfig.name} · 工作区配置</h1>
                        <p className="page-subtitle mono">{wsConfig.pack_dir}</p>
                      </div>
                      <div className="header-actions">
                        <button className="btn" onClick={() => triggerWorkspaceCommand("env doctor")}>
                          运行 env doctor
                        </button>
                        <button className="btn primary" onClick={() => triggerWorkspaceCommand("image build")}>
                          构建镜像
                        </button>
                        {(() => {
                          const cur = workspaces.find((w) => w.workspace_id === wsId);
                          return cur ? (
                            <button className="btn danger" onClick={() => openDeleteModal(cur)}>
                              删除工作区
                            </button>
                          ) : null;
                        })()}
                      </div>
                    </div>

                    {Array.from(grouped.entries()).map(([grp, items]) => (
                      <div className="section" key={grp}>
                        <div className="section-hd">
                          <span>{CONFIG_GROUP_LABELS[grp] || grp}</span>
                          <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                            {items.length} 项
                          </span>
                        </div>
                        <div className="section-bd p0">
                          <table>
                            <thead>
                              <tr>
                                <th style={{ width: "32%" }}>配置项</th>
                                <th>生效值</th>
                                <th style={{ width: 100, textAlign: "right" }}>来源</th>
                              </tr>
                            </thead>
                            <tbody>
                              {items.map((it: any) => (
                                <tr key={it.key}>
                                  <td className="mono" style={{ color: "var(--text-secondary)" }}>
                                    {it.key}
                                  </td>
                                  <td className="mono">{formatConfigValue(it.value)}</td>
                                  <td style={{ textAlign: "right" }}>
                                    <span className="badge mono">{it.source}</span>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    ))}
                  </>
                );
              })()}

              {view === "skill" && skillDetail && (
                <>
                  {skillDetail.lock_state.state === "external_cli" && (
                    <div className="banner amber">
                      <span>
                        外部终端 CLI 正在运行（<code>workflow.lock</code> 占用，当前任务：
                        <code>{skillDetail.lock_state.command}</code>），写触发按钮已锁定并每 3 秒自动刷新。
                      </span>
                    </div>
                  )}
                  {skillDetail.status.tampered && (
                    <div className="banner red">
                      <span>
                        哈希锁不匹配：<code>holdout/</code> 内容自锁版后发生变化，已阻断依赖锁定的阶段操作。
                      </span>
                    </div>
                  )}

                  {/* Skill Header */}
                  <div className="page-header" style={{ marginBottom: 16 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                      <h1 className="page-title mono">{skillDetail.skill}</h1>
                      <span className={`badge ${stageTone(skillDetail.status.stage)}`} title={`stage: ${skillDetail.status.stage}`}>
                        <span className={`dot ${stageTone(skillDetail.status.stage)}`} />
                        {STAGE_LABELS[skillDetail.status.stage] || skillDetail.status.stage}
                      </span>
                      <span className="status-inline" style={{ fontSize: 12 }}>
                        {skillDetail.status.locked ? <IconLock size={12} /> : <IconUnlock size={12} />}
                        {skillDetail.status.tampered ? "锁异常" : skillDetail.status.locked ? "题集已锁" : "未锁版"}
                      </span>
                      <span className="mono" style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        · {skillDetail.fingerprint}
                      </span>
                    </div>
                  </div>

                  {/* Unified Workflow Track + Smart Next Action Bar (Zero border-left stripe, zero 8 floating boxes) */}
                  <div className="workflow-panel">
                    <div className="pipeline-track">
                      {STAGE_ORDER.map((st, idx) => {
                        const cur = stageIndex(skillDetail.status.stage);
                        const isDeliveredAll = skillDetail.status.stage === "delivered";
                        const cls = isDeliveredAll || idx < cur ? "done" : idx === cur ? "current" : "";
                        return (
                          <div key={st.key} className={`pipeline-node ${cls}`}>
                            <span>
                              <span className="node-idx">{idx + 1}</span>
                              {st.label}
                            </span>
                            <span className="node-mark">
                              {cls === "done" ? <IconCheck size={12} /> : cls === "current" ? <span className="dot blue" /> : null}
                            </span>
                          </div>
                        );
                      })}
                    </div>

                    <div className="workflow-action-row">
                      <div className="workflow-next-info">
                        <span style={{ fontSize: 12, color: "var(--text-muted)", fontWeight: 500 }}>建议命令</span>
                        <code
                          className="cmd-chip"
                          style={{ maxWidth: 460 }}
                          title={skillDetail.status.next_cmd}
                        >
                          {compactNextCmd(skillDetail.status.next_cmd)}
                        </code>
                        <button
                          className="btn ghost sm"
                          title="复制完整 CLI 命令"
                          onClick={() => handleCopyText(skillDetail.status.next_cmd, "建议 CLI 命令")}
                        >
                          <IconCopy /> 复制
                        </button>
                      </div>

                      <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                        <button className="btn sm" onClick={() => setAdvancedOpen((v) => !v)}>
                          单步契约命令 {advancedOpen ? <IconChevronUp size={12} /> : <IconChevronDown size={12} />}
                        </button>
                        {renderSmartPrimaryAction()}
                      </div>
                    </div>

                    {advancedOpen && (
                      <div className="advanced-drawer">
                        <div className="advanced-grid">
                          {(skillDetail.actions || []).map((act: any) => (
                            <div key={act.command} className={`cmd-card ${act.enabled ? "" : "disabled"}`}>
                              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                <strong className="mono" style={{ fontSize: 12 }}>
                                  {act.command}
                                </strong>
                                <button
                                  className="btn sm"
                                  disabled={!act.enabled}
                                  onClick={() => triggerSkillCommand(act.command)}
                                >
                                  {act.enabled ? "执行" : "受限"}
                                </button>
                              </div>
                              <div style={{ fontSize: 11.5, color: act.enabled ? "var(--text-muted)" : "var(--red-fg)" }}>
                                {act.enabled ? "满足当前阶段契约" : act.reason}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Clean Minimalist Sticky Underline Tabs */}
                  <div className="tabs sticky-tabs">
                    <div
                      className={`tab ${tab === "overview" ? "active" : ""}`}
                      onClick={() => navigate({ view: "skill", wsId, skillId, tab: "overview" })}
                    >
                      概览与迭代
                    </div>
                    <div
                      className={`tab ${tab === "dataset" ? "active" : ""}`}
                      onClick={() => navigate({ view: "skill", wsId, skillId, tab: "dataset" })}
                    >
                      题集与门禁 1
                      {datasetInfo?.exists && (
                        <span className="mono" style={{ fontSize: 11, color: "var(--text-muted)" }}>
                          ({(datasetInfo.splits?.dev?.execution?.length || 0) + (datasetInfo.splits?.holdout?.execution?.length || 0)})
                        </span>
                      )}
                    </div>
                    <div
                      className={`tab ${tab === "gate2" ? "active" : ""}`}
                      onClick={() => navigate({ view: "skill", wsId, skillId, tab: "gate2" })}
                    >
                      门禁 2 与交付
                      {skillDetail.status.stage === "accepted" && <span className="dot amber" />}
                    </div>
                    <div
                      className={`tab ${tab === "artifacts" ? "active" : ""}`}
                      onClick={() => navigate({ view: "skill", wsId, skillId, tab: "artifacts" })}
                    >
                      产物文件树
                    </div>
                  </div>

                  {tab === "overview" && (
                    <>
                      {skillDetail.metrics ? (
                        <>
                          <div className="summary-bar">
                            <div className="summary-metrics">
                              {(skillDetail.metrics.cards || []).map((c: any, idx: number) => (
                                <span key={c.key} style={{ display: "inline-flex", alignItems: "center", gap: 14 }}>
                                  {idx > 0 && <span className="summary-sep" />}
                                  <span className="summary-metric">
                                    {c.label} <strong>{c.value}</strong>
                                  </span>
                                </span>
                              ))}
                            </div>
                          </div>

                          {skillDetail.metrics.rounds?.length > 0 && (
                            <div className="section">
                              <div className="section-hd">
                                <span>迭代台账明细 (ledger.jsonl)</span>
                                <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                                  {skillDetail.metrics.rounds.length} 条记录
                                </span>
                              </div>
                              <div className="section-bd p0">
                                <table>
                                  <thead>
                                    <tr>
                                      <th className="num" style={{ width: 64 }}>轮次</th>
                                      <th>版本</th>
                                      <th>事件</th>
                                      <th className="num">累计物理 Token</th>
                                      <th className="num">累计费用 ($)</th>
                                      <th>说明</th>
                                    </tr>
                                  </thead>
                                  <tbody>
                                    {skillDetail.metrics.rounds.map((r: any, i: number) => (
                                      <tr key={i}>
                                        <td className="num">{r.round ?? "-"}</td>
                                        <td className="mono" style={{ fontWeight: 600 }}>{r.revision}</td>
                                        <td className="mono">{r.event}</td>
                                        <td className="num">
                                          {r.total_tokens != null ? Number(r.total_tokens).toLocaleString() : "—"}
                                        </td>
                                        <td className="num">
                                          {r.cost_usd != null ? Number(r.cost_usd).toFixed(4) : "—"}
                                        </td>
                                        <td style={{ color: "var(--text-muted)" }}>{r.note || "—"}</td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            </div>
                          )}
                        </>
                      ) : (
                        <div className="section">
                          <div className="section-bd" style={{ padding: 28, textAlign: "center", color: "var(--text-muted)" }}>
                            尚无评测指标数据，请先完成题集锁版与基线评测。
                          </div>
                        </div>
                      )}

                      {skillDetail.diffs?.length > 0 && (
                        <div className="section">
                          <div className="section-hd">
                            <span>技能文本变更对比（原版 vs 最新候选/定稿）</span>
                            <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                              只读 scripts/ 受保护
                            </span>
                          </div>
                          <div className="section-bd p0">
                            {skillDetail.diffs.map((d: any) => (
                              <div key={d.path} style={{ borderBottom: "1px solid var(--border)" }}>
                                <div
                                  style={{
                                    padding: "7px 14px",
                                    background: "var(--surface)",
                                    fontSize: 12,
                                    display: "flex",
                                    justifyContent: "space-between",
                                    alignItems: "center",
                                  }}
                                  className="mono"
                                >
                                  <strong>{d.path}</strong>
                                  <span style={{ color: "var(--text-muted)" }}>
                                    {d.orig_chars.toLocaleString()} → {d.cand_chars.toLocaleString()} 字符
                                  </span>
                                </div>
                                {renderColorizedDiff(d.unified_diff || "")}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </>
                  )}

                  {tab === "dataset" && (
                    <DatasetPanel
                      wsId={wsId}
                      skillId={skillId}
                      datasetInfo={datasetInfo}
                      lockBusy={skillDetail.lock_state.state !== "idle"}
                      onTriggerCommand={triggerSkillCommand}
                    />
                  )}

                  {tab === "gate2" && gate2Info && (
                    <>
                      {!gate2Info.ready ? (
                        <div className="section">
                          <div className="section-bd" style={{ padding: 32, textAlign: "center", color: "var(--text-muted)" }}>
                            当前尚无冻结版本或留出集终验报告。完成开发集复核后执行冻结与终验即可在此审阅。
                          </div>
                        </div>
                      ) : (
                        <>
                          {/* Summary strip for Gate 2 */}
                          <div className="summary-bar">
                            <div className="summary-metrics">
                              <span className="summary-metric">
                                冻结版本 <strong>{gate2Info.version}</strong>
                              </span>
                              <span className="summary-sep" />
                              <span className="summary-metric">
                                准入建议 <strong>{gate2Info.verdict || "—"}</strong>
                              </span>
                              {gate2Info.judge?.quality_score != null && (
                                <>
                                  <span className="summary-sep" />
                                  <span className="summary-metric">
                                    双盲评审{" "}
                                    <strong>
                                      胜 {gate2Info.judge.release_wins ?? 0} / 平 {gate2Info.judge.ties ?? 0} / 负{" "}
                                      {gate2Info.judge.original_wins ?? 0}
                                    </strong>
                                  </span>
                                </>
                              )}
                              <span className="summary-sep" />
                              <span className="summary-metric">
                                交付状态{" "}
                                <strong style={{ color: gate2Info.delivered ? "var(--green-fg)" : "var(--text-muted)" }}>
                                  {gate2Info.delivered ? "已导出只读补丁" : "未交付"}
                                </strong>
                              </span>
                            </div>

                            {gate2Info.patch_text && (
                              <div style={{ display: "flex", gap: 6 }}>
                                <button className="btn sm" onClick={() => setShowPatchModal(true)}>
                                  预览补丁
                                </button>
                                <button
                                  className="btn primary sm"
                                  onClick={() =>
                                    downloadTextFile(
                                      gate2Info.patch_filename || `${skillId}-${gate2Info.version}.patch`,
                                      gate2Info.patch_text
                                    )
                                  }
                                >
                                  <IconDownload /> 下载 .patch
                                </button>
                              </div>
                            )}
                          </div>

                          {gate2Info.criteria?.length > 0 && (
                            <div className="section">
                              <div className="section-hd">
                                <span>确定性准入检查项 ({gate2Info.version})</span>
                              </div>
                              <div className="section-bd">
                                <div className="criteria-grid">
                                  {gate2Info.criteria.map((c: any) => (
                                    <div key={c.key} className={`crit-item ${c.passed ? "pass" : "fail"}`}>
                                      <span>{c.label}</span>
                                      <span className="crit-mark mono">
                                        {c.passed ? <IconCheck /> : <IconX />}
                                      </span>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            </div>
                          )}

                          {/* Gate 2 Decision Closure: Read-only audit card when already decided/delivered, editable form when awaiting decision */}
                          {gate2Info.decisions?.length > 0 && skillDetail.status.stage !== "accepted" ? (
                            <div className="section">
                              <div className="section-hd">
                                <span>人工门禁 2 裁决记录</span>
                                <span className="badge green mono">
                                  {gate2Info.decisions[gate2Info.decisions.length - 1].verdict}
                                </span>
                              </div>
                              <div className="section-bd" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                                {gate2Info.decisions.map((d: any, idx: number) => (
                                  <div
                                    key={idx}
                                    style={{
                                      display: "flex",
                                      justifyContent: "space-between",
                                      gap: 12,
                                      fontSize: 12.5,
                                      borderBottom:
                                        idx < gate2Info.decisions.length - 1 ? "1px solid var(--border-subtle)" : "none",
                                      paddingBottom: idx < gate2Info.decisions.length - 1 ? 8 : 0,
                                    }}
                                  >
                                    <div>
                                      <strong className="mono">{d.verdict}</strong>
                                      {d.note && <span style={{ marginLeft: 10, color: "var(--text-secondary)" }}>{d.note}</span>}
                                    </div>
                                    <span className="mono" style={{ color: "var(--text-muted)", fontSize: 11.5 }}>
                                      {String(d.decided_at_utc || "").slice(0, 19).replace("T", " ")} UTC
                                    </span>
                                  </div>
                                ))}
                              </div>
                            </div>
                          ) : (
                            <div className="section">
                              <div className="section-hd">
                                <span>人工门禁 2 裁决提交</span>
                                <span className="sub">skill-rsi decide</span>
                              </div>
                              <div className="section-bd" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                                <div style={{ display: "flex", gap: 18 }}>
                                  {(["adopt", "reject", "retest"] as const).map((v) => (
                                    <label key={v} style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                                      <input
                                        type="radio"
                                        name="verdict"
                                        checked={verdict === v}
                                        onChange={() => setVerdict(v)}
                                      />
                                      <strong className="mono">{v}</strong>
                                    </label>
                                  ))}
                                </div>
                                {verdict === "adopt" && (
                                  <label style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                                    <input
                                      type="checkbox"
                                      checked={autoDeliver}
                                      onChange={(e) => setAutoDeliver(e.target.checked)}
                                    />
                                    采用后自动导出只读交付补丁
                                  </label>
                                )}
                                {verdict === "reject" && (
                                  <label style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                                    <input
                                      type="checkbox"
                                      checked={nextRound}
                                      onChange={(e) => setNextRound(e.target.checked)}
                                    />
                                    勾选 <code>--next-round</code> 自动轮转并增量准备新留出题
                                  </label>
                                )}
                                {gate2Info.judge?.reproducible_regressions?.length > 0 && verdict === "adopt" && (
                                  <div className="banner orange" style={{ marginBottom: 0 }}>
                                    <label style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                                      <input
                                        type="checkbox"
                                        checked={ackReg}
                                        onChange={(e) => setAckReg(e.target.checked)}
                                      />
                                      确认接受可复现回归：{gate2Info.judge.reproducible_regressions.join("、")}
                                    </label>
                                  </div>
                                )}
                                <textarea
                                  className="ctrl"
                                  rows={3}
                                  placeholder="填写裁决依据或备注 (--note)..."
                                  value={note}
                                  onChange={(e) => setNote(e.target.value)}
                                />
                                <div style={{ display: "flex", justifyContent: "flex-end" }}>
                                  <button className="btn primary" onClick={handleDecide}>
                                    提交人工裁决
                                  </button>
                                </div>
                              </div>
                            </div>
                          )}

                          {gate2Info.report_md && (
                            <div className="section">
                              <div className="section-hd">
                                <span>留出集终验审阅报告 (REPORT.md)</span>
                                <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                                  <button
                                    className="btn sm"
                                    onClick={() => setReportExpanded((v) => !v)}
                                  >
                                    {reportExpanded ? "收起至滚动窗口" : "展开全文阅读"}
                                  </button>
                                  <div className="seg-tabs">
                                    <button
                                      className={`seg-tab ${reportMdMode === "preview" ? "active" : ""}`}
                                      onClick={() => setReportMdMode("preview")}
                                    >
                                      预览
                                    </button>
                                    <button
                                      className={`seg-tab ${reportMdMode === "raw" ? "active" : ""}`}
                                      onClick={() => setReportMdMode("raw")}
                                    >
                                      原文
                                    </button>
                                  </div>
                                </div>
                              </div>
                              <div className={reportExpanded ? "report-container expanded" : "report-container"}>
                                {reportMdMode === "preview" ? (
                                  <MarkdownPreview content={gate2Info.report_md} />
                                ) : (
                                  <pre className="code-pre">{gate2Info.report_md}</pre>
                                )}
                              </div>
                            </div>
                          )}
                        </>
                      )}
                    </>
                  )}

                  {tab === "artifacts" && (() => {
                    const treeNodes = buildArtifactTree(artifactFiles, artifactQuery);
                    const forceExpand = artifactQuery.trim().length > 0;
                    const toggleDir = (key: string) => {
                      setExpandedDirs((prev) => {
                        const next = new Set(prev);
                        if (next.has(key)) next.delete(key);
                        else next.add(key);
                        return next;
                      });
                    };
                    const renderNodes = (nodes: TreeNode[], depth: number): any =>
                      nodes.map((node) => {
                        if (node.isDir) {
                          const open = forceExpand || expandedDirs.has(node.key);
                          return (
                            <div key={node.key}>
                              <div
                                className={`tree-folder ${depth === 0 ? "root-group" : ""}`}
                                style={{ paddingLeft: depth === 0 ? 8 : depth * 13 + 6 }}
                                onClick={() => toggleDir(node.key)}
                              >
                                <span style={{ display: "flex", alignItems: "center", gap: 5, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                  {open ? <IconChevronDown size={12} /> : <IconChevronRight size={12} />}
                                  <span>{node.name}</span>
                                </span>
                                <span className="tree-size mono">{node.fileCount}</span>
                              </div>
                              {open && renderNodes(node.children, depth + 1)}
                            </div>
                          );
                        }
                        const f = node.file!;
                        return (
                          <div
                            key={f.path}
                            className={`tree-item ${selectedArtifact === f.path ? "active" : ""}`}
                            style={{ paddingLeft: depth * 13 + 18 }}
                            onClick={() => handleSelectArtifact(f.path)}
                            title={f.path}
                          >
                            <span className="mono" style={{ display: "flex", alignItems: "center", gap: 6, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                              <IconFile size={12} style={{ color: "var(--text-subtle)" }} />
                              <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{node.name}</span>
                            </span>
                            <span className="tree-size mono">{formatBytes(f.size)}</span>
                          </div>
                        );
                      });

                    return (
                      <div className="split-pane">
                        <div className="pane-left" style={{ width: artLeftWidth }}>
                          <div className="tree-toolbar">
                            <input
                              className="ctrl"
                              style={{ flex: 1, minWidth: 0, height: 24, fontSize: 12 }}
                              placeholder="筛选文件..."
                              value={artifactQuery}
                              onChange={(e) => setArtifactQuery(e.target.value)}
                            />
                            <button
                              className="btn sm"
                              onClick={() => setExpandedDirs(new Set(collectDirKeys(treeNodes)))}
                            >
                              展开
                            </button>
                            <button className="btn sm" onClick={() => setExpandedDirs(new Set())}>
                              收起
                            </button>
                          </div>
                          {treeNodes.length > 0 ? (
                            renderNodes(treeNodes, 0)
                          ) : (
                            <div style={{ padding: 16, textAlign: "center", color: "var(--text-muted)", fontSize: 12 }}>
                              无匹配产物文件
                            </div>
                          )}
                        </div>
                        <div
                          className="pane-resizer"
                          onMouseDown={() => {
                            artDraggingRef.current = true;
                          }}
                        />
                        <div className="pane-right">
                          <div className="section-hd">
                            <span className="mono" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                              {selectedArtifact || "选择左侧文件预览"}
                            </span>
                            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                              {selectedArtifact.toLowerCase().endsWith(".md") && artifactPreview && !artifactPreview.binary && (
                                <div className="seg-tabs">
                                  <button
                                    className={`seg-tab ${artifactMdMode === "preview" ? "active" : ""}`}
                                    onClick={() => setArtifactMdMode("preview")}
                                  >
                                    预览
                                  </button>
                                  <button
                                    className={`seg-tab ${artifactMdMode === "raw" ? "active" : ""}`}
                                    onClick={() => setArtifactMdMode("raw")}
                                  >
                                    原文
                                  </button>
                                </div>
                              )}
                              {artifactPreview && <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>{formatBytes(artifactPreview.size)}</span>}
                              {artifactPreview?.truncated && <span className="badge orange">已截断 (2 MB)</span>}
                            </div>
                          </div>
                          {artifactPreview ? (
                            artifactPreview.binary ? (
                              <pre className="code-pre">（二进制文件，不支持文本预览）</pre>
                            ) : selectedArtifact.toLowerCase().endsWith(".md") && artifactMdMode === "preview" ? (
                              <MarkdownPreview content={artifactPreview.content} />
                            ) : /\.(diff|patch)$/i.test(selectedArtifact) ? (
                              renderColorizedDiff(artifactPreview.content)
                            ) : (
                              <pre className="code-pre">{artifactPreview.content}</pre>
                            )
                          ) : (
                            <pre className="code-pre">点击左侧目录展开层级，选择文件查看只读内容。</pre>
                          )}
                        </div>
                      </div>
                    );
                  })()}
                </>
              )}
            </div>
          </main>

          {/* Bottom Real-time Log Drawer with Historical Job Selector */}
          <section className={`log-drawer ${drawerOpen ? "expanded" : "collapsed"}`}>
            <div className="log-hd" onClick={() => setDrawerOpen((v) => !v)}>
              <span className="mono" style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                <IconTerminal />
                {activeJob
                  ? `${activeJob.command} (${activeJob.job_id}) · ${activeJob.status}`
                  : "任务日志"}
              </span>
              <div style={{ display: "flex", gap: 8, alignItems: "center" }} onClick={(e) => e.stopPropagation()}>
                {recentJobs.length > 0 && (
                  <select
                    className="mono"
                    style={{
                      background: "#27272a",
                      color: "#d4d4d8",
                      border: "1px solid #3f3f46",
                      borderRadius: 4,
                      fontSize: 11.5,
                      height: 22,
                      padding: "0 6px",
                    }}
                    value={activeJob?.job_id || ""}
                    onChange={(e) => {
                      const found = recentJobs.find((j) => j.job_id === e.target.value);
                      if (found) attachJobStream(found, true);
                    }}
                  >
                    {!activeJob && <option value="">选择历史任务 ({recentJobs.length})...</option>}
                    {recentJobs.map((j) => (
                      <option key={j.job_id} value={j.job_id}>
                        [{j.status}] {j.skill ? `${j.skill}: ` : ""}{j.command} ({j.job_id.slice(-6)})
                      </option>
                    ))}
                  </select>
                )}
                {activeJob?.status === "running" && (
                  <button className="btn danger sm" onClick={handleAbort}>
                    <IconStop /> 中止
                  </button>
                )}
                <button
                  className="btn sm"
                  style={{ background: "#27272a", color: "#d4d4d8", borderColor: "#3f3f46" }}
                  onClick={() => setDrawerOpen((v) => !v)}
                >
                  {drawerOpen ? "收起" : "展开"}
                </button>
              </div>
            </div>
            <div className="log-body" ref={logBodyRef}>
              {logLines.join("\n") || "（尚无任务输出）"}
            </div>
          </section>
        </div>
      </div>

      {/* Run Parameters Modal */}
      {runParamModal && (
        <div className="modal-backdrop" onClick={() => setRunParamModal(null)}>
          <div className="modal" style={{ width: 440 }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-hd">
              <span>运行参数配置 ({runParamModal.command})</span>
              <button className="btn sm" onClick={() => setRunParamModal(null)}>
                关闭
              </button>
            </div>
            <div className="modal-bd">
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                <label className="field-label">
                  <span>最大迭代轮次 (--max-rounds)</span>
                  <input
                    className="ctrl mono"
                    value={runParamModal.maxRounds}
                    onChange={(e) => setRunParamModal({ ...runParamModal, maxRounds: e.target.value })}
                  />
                </label>
                <label className="field-label">
                  <span>单轮试次数 (--attempts)</span>
                  <input
                    className="ctrl mono"
                    value={runParamModal.attempts}
                    onChange={(e) => setRunParamModal({ ...runParamModal, attempts: e.target.value })}
                  />
                </label>
              </div>
              <label className="field-label">
                <span>费用预算上限 USD (--max-cost-usd，可选)</span>
                <input
                  className="ctrl mono"
                  placeholder="留空不限"
                  value={runParamModal.maxCostUsd}
                  onChange={(e) => setRunParamModal({ ...runParamModal, maxCostUsd: e.target.value })}
                />
              </label>
              <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12.5 }}>
                <input
                  type="checkbox"
                  checked={runParamModal.noJudge}
                  onChange={(e) => setRunParamModal({ ...runParamModal, noJudge: e.target.checked })}
                />
                跳过留出集双盲大模型评审 (--no-judge)
              </label>
            </div>
            <div className="modal-ft">
              <button className="btn" onClick={() => setRunParamModal(null)}>
                取消
              </button>
              <button
                className="btn primary"
                onClick={() => {
                  const args: string[] = [];
                  if (runParamModal.maxRounds.trim()) args.push("--max-rounds", runParamModal.maxRounds.trim());
                  if (runParamModal.attempts.trim()) args.push("--attempts", runParamModal.attempts.trim());
                  if (runParamModal.maxCostUsd.trim()) args.push("--max-cost-usd", runParamModal.maxCostUsd.trim());
                  if (runParamModal.noJudge) args.push("--no-judge");
                  const cmd = runParamModal.command;
                  setRunParamModal(null);
                  triggerSkillCommand(cmd, args);
                }}
              >
                <IconPlay /> 启动任务
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Patch Preview Modal */}
      {showPatchModal && gate2Info?.patch_text && (
        <div className="modal-backdrop" onClick={() => setShowPatchModal(false)}>
          <div className="modal" style={{ width: 760 }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-hd">
              <span className="mono">{gate2Info.patch_filename || `${skillId}-${gate2Info.version}.patch`}</span>
              <button className="btn sm" onClick={() => setShowPatchModal(false)}>
                关闭
              </button>
            </div>
            <div className="modal-bd" style={{ padding: 0 }}>
              {renderColorizedDiff(gate2Info.patch_text)}
            </div>
            <div className="modal-ft">
              <button
                className="btn"
                onClick={() => handleCopyText(gate2Info.patch_text, "补丁内容")}
              >
                <IconCopy /> 复制补丁
              </button>
              <button
                className="btn primary"
                onClick={() =>
                  downloadTextFile(
                    gate2Info.patch_filename || `${skillId}-${gate2Info.version}.patch`,
                    gate2Info.patch_text
                  )
                }
              >
                <IconDownload /> 下载 .patch
              </button>
            </div>
          </div>
        </div>
      )}

      {showInitModal && (
        <div className="modal-backdrop" onClick={() => setShowInitModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-hd">
              <span>初始化工作区 (skill-rsi workspace init)</span>
              <button className="btn sm" onClick={() => setShowInitModal(false)}>
                关闭
              </button>
            </div>
            <div className="modal-bd">
              <label className="field-label">
                <span>工作区名称 *</span>
                <input
                  className="ctrl mono"
                  placeholder="例如: my-pack"
                  value={initName}
                  onChange={(e) => setInitName(e.target.value)}
                />
              </label>
              <label className="field-label">
                <span>存放目录（留空则默认建在当前仓库 workspaces/&lt;名称&gt;）</span>
                <div style={{ display: "flex", gap: 6 }}>
                  <input
                    className="ctrl mono"
                    style={{ flex: 1, minWidth: 0 }}
                    placeholder="可选：点击右侧选择文件夹，或留空使用默认位置"
                    value={initOutDir}
                    onChange={(e) => setInitOutDir(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn"
                    onClick={() => openFolderPicker("选择工作区存放目录", initOutDir, (p) => setInitOutDir(p))}
                  >
                    选择文件夹…
                  </button>
                </div>
              </label>
              <label className="field-label">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span>上游技能源路径（多个用逗号或换行分隔，支持路径变量）</span>
                  <button
                    type="button"
                    className="btn sm"
                    onClick={() =>
                      openFolderPicker("选择上游技能源目录", "", (p) =>
                        setInitUpstream((prev) => (prev.trim() ? `${prev.trim()}\n${p}` : p))
                      )
                    }
                  >
                    + 选择上游目录…
                  </button>
                </div>
                <textarea
                  className="ctrl mono"
                  rows={2}
                  placeholder="${SKILL_RSI_MY_ROOT}/skills"
                  value={initUpstream}
                  onChange={(e) => setInitUpstream(e.target.value)}
                />
              </label>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                <label className="field-label">
                  <span>被测 Agent</span>
                  <select className="ctrl" value={initAgent} onChange={(e) => setInitAgent(e.target.value)}>
                    <option value="opencode">opencode</option>
                    <option value="claude_code">claude_code</option>
                    <option value="codex">codex</option>
                    <option value="gemini_cli">gemini_cli</option>
                    <option value="qwen_code">qwen_code</option>
                  </select>
                </label>
                <label className="field-label">
                  <span>被测模型（可选）</span>
                  <input
                    className="ctrl mono"
                    placeholder="留空使用默认模型"
                    value={initModel}
                    onChange={(e) => setInitModel(e.target.value)}
                  />
                </label>
              </div>
              <label className="field-label">
                <span>基础镜像</span>
                <input
                  className="ctrl mono"
                  value={initBaseImage}
                  onChange={(e) => setInitBaseImage(e.target.value)}
                />
              </label>
              <label className="field-label">
                <span>描述（可选）</span>
                <input
                  className="ctrl"
                  placeholder="工作区用途说明"
                  value={initDesc}
                  onChange={(e) => setInitDesc(e.target.value)}
                />
              </label>
            </div>
            <div className="modal-ft">
              <button className="btn" onClick={() => setShowInitModal(false)}>
                取消
              </button>
              <button
                className="btn primary"
                disabled={initSubmitting || !initName.trim()}
                onClick={handleInitWorkspace}
              >
                {initSubmitting ? "初始化中..." : "创建并初始化"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showAddModal && (
        <div className="modal-backdrop" onClick={() => setShowAddModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-hd">
              <span>添加已有外部工作区</span>
              <button className="btn sm" onClick={() => setShowAddModal(false)}>
                关闭
              </button>
            </div>
            <div className="modal-bd">
              <div className="field-hint">
                注册记录保存在本机 <code>~/.config/skill-rsi/ui.json</code>，不污染仓库文件。
              </div>
              <label className="field-label">
                <span>包含 pack.toml 的本地目录路径 *</span>
                <div style={{ display: "flex", gap: 6 }}>
                  <input
                    className="ctrl mono"
                    style={{ flex: 1, minWidth: 0 }}
                    placeholder="点击右侧按钮选择本地工作区目录"
                    value={addPath}
                    onChange={(e) => setAddPath(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn"
                    onClick={() =>
                      openFolderPicker("选择包含 pack.toml 的工作区目录", addPath, (p) => setAddPath(p), true)
                    }
                  >
                    选择文件夹…
                  </button>
                </div>
              </label>
            </div>
            <div className="modal-ft">
              <button className="btn" onClick={() => setShowAddModal(false)}>
                取消
              </button>
              <button className="btn primary" disabled={!addPath.trim()} onClick={handleRegisterExternal}>
                添加
              </button>
            </div>
          </div>
        </div>
      )}

      {deleteTarget && (
        <div className="modal-backdrop" onClick={() => setDeleteTarget(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-hd">
              <span>删除工作区：{deleteTarget.name}</span>
              <button className="btn sm" onClick={() => setDeleteTarget(null)}>
                关闭
              </button>
            </div>
            <div className="modal-bd">
              <div className="field-hint">
                目录路径：<code className="mono">{deleteTarget.path}</code>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <label>
                  <input
                    type="radio"
                    name="delMode"
                    checked={deleteMode === "soft"}
                    onChange={() => setDeleteMode("soft")}
                  />{" "}
                  <strong>软删除（移入回收站）</strong>
                  <span className="field-hint" style={{ display: "block", marginLeft: 20 }}>
                    仅从控制台活跃列表隐藏，保留本地磁盘文件与 Git 状态，可随时在首页「回收站」一键恢复。
                  </span>
                </label>
                <label>
                  <input
                    type="radio"
                    name="delMode"
                    checked={deleteMode === "hard"}
                    onChange={() => setDeleteMode("hard")}
                  />{" "}
                  <strong style={{ color: "var(--red-fg)" }}>永久删除（删除本地目录）</strong>
                  <span className="field-hint" style={{ display: "block", marginLeft: 20 }}>
                    彻底删除本地目录及其下全部题集、配置与产物文件，不可恢复。
                  </span>
                </label>
              </div>

              {deleteMode === "hard" && (
                <>
                  <div className="banner red" style={{ marginBottom: 0 }}>
                    <span>
                      将永久删除 <code className="mono">{deleteTarget.path}</code>，不可恢复。
                    </span>
                  </div>
                  <label className="field-label">
                    <span>
                      请输入工作区标识 <code className="mono">{deleteTarget.workspace_id}</code> 以确认永久删除：
                    </span>
                    <input
                      className="ctrl mono"
                      placeholder={deleteTarget.workspace_id}
                      value={deleteConfirm}
                      onChange={(e) => setDeleteConfirm(e.target.value)}
                    />
                  </label>
                </>
              )}
            </div>
            <div className="modal-ft">
              <button className="btn" onClick={() => setDeleteTarget(null)}>
                取消
              </button>
              <button
                className={`btn ${deleteMode === "hard" ? "danger" : "primary"}`}
                disabled={deleteMode === "hard" && deleteConfirm.trim() !== deleteTarget.workspace_id}
                onClick={handleDeleteWorkspace}
              >
                {deleteMode === "hard" ? "确认永久删除" : "确认软删除"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showTrashModal && (
        <div className="modal-backdrop" onClick={() => setShowTrashModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-hd">
              <span>工作区回收站（软删除）</span>
              <button className="btn sm" onClick={() => setShowTrashModal(false)}>
                关闭
              </button>
            </div>
            <div className="modal-bd">
              {(overview?.soft_deleted || []).length === 0 ? (
                <div style={{ padding: 20, textAlign: "center", color: "var(--text-muted)" }}>
                  回收站为空。软删除的工作区会暂存于此并保留本地文件。
                </div>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>工作区</th>
                      <th>本地路径</th>
                      <th style={{ textAlign: "right" }}>操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(overview?.soft_deleted || []).map((item) => (
                      <tr key={item.path}>
                        <td className="mono" style={{ fontWeight: 600 }}>
                          {item.name}
                        </td>
                        <td className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                          {item.path}
                        </td>
                        <td style={{ textAlign: "right" }}>
                          <div style={{ display: "inline-flex", gap: 6 }}>
                            <button className="btn sm" onClick={() => handleRestoreWorkspace(item.path)}>
                              恢复
                            </button>
                            <button
                              className="btn danger sm"
                              disabled={!item.exists}
                              onClick={() => handlePurgeFromTrash(item)}
                            >
                              永久删除
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
            <div className="modal-ft">
              <button className="btn" onClick={() => setShowTrashModal(false)}>
                关闭
              </button>
            </div>
          </div>
        </div>
      )}

      {folderPicker && (
        <FolderPickerModal
          title={folderPicker.title}
          initialDir={folderPicker.initialDir}
          highlightPackToml={folderPicker.highlightPackToml}
          onSelect={folderPicker.onSelect}
          onClose={() => setFolderPicker(null)}
        />
      )}

      {toast && (
        <div className={`toast ${toast.kind === "error" ? "error" : ""}`}>
          <span>{toast.text}</span>
        </div>
      )}
    </div>
  );
}
