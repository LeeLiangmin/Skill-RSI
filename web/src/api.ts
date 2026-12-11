export interface SkillOverviewItem {
  skill: string;
  stage: string;
  stage_source: string;
  locked: boolean;
  tampered: boolean;
  latest_cand: string;
  latest_release: string;
  verdict: string;
  next_cmd: string;
  lock_state: "idle" | "ui_job" | "external_cli";
  active_job_id: string;
  metrics_brief: { pass_rate: string; token_delta: string };
}

export interface WorkspaceOverviewItem {
  workspace_id: string;
  name: string;
  path: string;
  source: string;
  agent?: string;
  model?: string;
  fingerprint?: string;
  eval_profile?: string;
  error: string;
  skills: SkillOverviewItem[];
}

export interface SoftDeletedWorkspace {
  name: string;
  path: string;
  exists: boolean;
}

export interface WorkspacesResponse {
  summary: { workspaces: number; skills: number; pending_gates: number; active_runs: number; soft_deleted?: number };
  workspaces: WorkspaceOverviewItem[];
  soft_deleted?: SoftDeletedWorkspace[];
}

export interface JobSummary {
  job_id: string;
  workspace_id: string;
  skill: string;
  command: string;
  status: "running" | "succeeded" | "failed" | "aborted";
  exit_code: number | null;
  started_at_utc: string;
  finished_at_utc: string;
  log_lines: number;
}

async function jsonFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (body?.detail) msg = String(body.detail);
    } catch {
      // ignore non-JSON error
    }
    throw new Error(msg);
  }
  return (await res.json()) as T;
}

export interface DirListResponse {
  current: string;
  parent: string;
  has_pack_toml: boolean;
  roots: Array<{ label: string; path: string }>;
  dirs: Array<{ name: string; path: string; has_pack_toml: boolean }>;
}

export const api = {
  listDirs: (path = "") =>
    jsonFetch<DirListResponse>(`/api/fs/list-dirs${path ? `?path=${encodeURIComponent(path)}` : ""}`),
  workspaces: () => jsonFetch<WorkspacesResponse>("/api/workspaces"),
  initWorkspace: (payload: {
    name: string;
    out_dir?: string;
    upstream_roots?: string[];
    base_image?: string;
    agent?: string;
    model?: string;
    description?: string;
  }) =>
    jsonFetch<{ workspace_id: string; path: string; source: string }>("/api/workspaces/init", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  registerWorkspace: (path: string) =>
    jsonFetch("/api/workspaces/registry", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }),
  deleteWorkspace: (ws: string, payload: { mode: "soft" | "hard"; confirm_name: string }) =>
    jsonFetch<{ workspace_id: string; path: string; mode: string; deleted_files: boolean }>(
      `/api/workspaces/${encodeURIComponent(ws)}/delete`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    ),
  restoreWorkspace: (path: string) =>
    jsonFetch<{ restored: string; name: string }>("/api/workspaces/restore", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path }),
    }),
  purgeWorkspace: (path: string, confirm_name: string) =>
    jsonFetch<{ workspace_id: string; path: string; deleted_files: boolean }>("/api/workspaces/purge", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path, confirm_name }),
    }),
  workspaceConfig: (ws: string) => jsonFetch<any>(`/api/workspaces/${encodeURIComponent(ws)}/config`),
  skillDetail: (ws: string, skill: string) =>
    jsonFetch<any>(`/api/workspaces/${encodeURIComponent(ws)}/skills/${encodeURIComponent(skill)}`),
  datasetOverview: (ws: string, skill: string) =>
    jsonFetch<any>(`/api/workspaces/${encodeURIComponent(ws)}/skills/${encodeURIComponent(skill)}/dataset`),
  gate2Overview: (ws: string, skill: string, version = "") =>
    jsonFetch<any>(
      `/api/workspaces/${encodeURIComponent(ws)}/skills/${encodeURIComponent(skill)}/gate2${
        version ? `?version=${encodeURIComponent(version)}` : ""
      }`
    ),
  artifactTree: (ws: string, skill: string) =>
    jsonFetch<{ files: Array<{ group: string; path: string; rel?: string; name: string; size: number }> }>(
      `/api/workspaces/${encodeURIComponent(ws)}/skills/${encodeURIComponent(skill)}/artifacts/tree`
    ),
  artifactContent: (ws: string, skill: string, path: string) =>
    jsonFetch<{ path: string; size: number; binary: boolean; truncated: boolean; content: string }>(
      `/api/workspaces/${encodeURIComponent(ws)}/skills/${encodeURIComponent(skill)}/artifacts/content?path=${encodeURIComponent(path)}`
    ),
  startSkillJob: (ws: string, skill: string, command: string, args: string[] = []) =>
    jsonFetch<JobSummary>(
      `/api/workspaces/${encodeURIComponent(ws)}/skills/${encodeURIComponent(skill)}/jobs`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command, args }),
      }
    ),
  startWorkspaceJob: (ws: string, command: string, args: string[] = []) =>
    jsonFetch<JobSummary>(`/api/workspaces/${encodeURIComponent(ws)}/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command, args }),
    }),
  decide: (ws: string, skill: string, payload: any) =>
    jsonFetch<JobSummary>(
      `/api/workspaces/${encodeURIComponent(ws)}/skills/${encodeURIComponent(skill)}/decide`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    ),
  listJobs: (ws = "", skill = "") =>
    jsonFetch<{ jobs: JobSummary[] }>(
      `/api/jobs?workspace_id=${encodeURIComponent(ws)}&skill=${encodeURIComponent(skill)}`
    ),
  abortJob: (jobId: string) =>
    jsonFetch<JobSummary>(`/api/jobs/${encodeURIComponent(jobId)}/abort`, { method: "POST" }),
};
