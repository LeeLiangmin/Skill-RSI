import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { IconBookmark, IconCheck, IconFile, IconLock, IconPlay, IconUnlock, IconX } from "./Icons";
import { MarkdownPreview } from "./MarkdownPreview";

interface DatasetPanelProps {
  wsId: string;
  skillId: string;
  datasetInfo: any;
  lockBusy: boolean;
  onTriggerCommand: (command: string, args?: string[]) => void;
}

type SelectionKind =
  | { type: "exec"; split: "dev" | "holdout"; id: string }
  | { type: "trigger"; split: "dev" | "holdout" }
  | { type: "clauses" }
  | { type: "manifest" }
  | { type: "review" };

export function DatasetPanel({
  wsId,
  skillId,
  datasetInfo,
  lockBusy,
  onTriggerCommand,
}: DatasetPanelProps) {
  const devExec: any[] = datasetInfo?.splits?.dev?.execution || [];
  const holdExec: any[] = datasetInfo?.splits?.holdout?.execution || [];
  const devTrig: any[] = datasetInfo?.splits?.dev?.trigger_evals || [];
  const holdTrig: any[] = datasetInfo?.splits?.holdout?.trigger_evals || [];

  const [selection, setSelection] = useState<SelectionKind>(() => {
    if (devExec.length > 0) return { type: "exec", split: "dev", id: devExec[0].id };
    if (holdExec.length > 0) return { type: "exec", split: "holdout", id: holdExec[0].id };
    if (devTrig.length > 0) return { type: "trigger", split: "dev" };
    return { type: "manifest" };
  });

  const [activeFileRel, setActiveFileRel] = useState("");
  const [fileContent, setFileContent] = useState<string>("");
  const [fileLoading, setFileLoading] = useState(false);

  // Draggable split pane width
  const [leftWidth, setLeftWidth] = useState(290);
  const draggingRef = useRef(false);

  useEffect(() => {
    function onMove(e: MouseEvent) {
      if (!draggingRef.current) return;
      setLeftWidth((prev) => Math.max(220, Math.min(520, prev + e.movementX)));
    }
    function onUp() {
      draggingRef.current = false;
    }
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
  }, []);

  useEffect(() => {
    if (devExec.length > 0) {
      setSelection({ type: "exec", split: "dev", id: devExec[0].id });
    } else if (holdExec.length > 0) {
      setSelection({ type: "exec", split: "holdout", id: holdExec[0].id });
    } else if (devTrig.length > 0) {
      setSelection({ type: "trigger", split: "dev" });
    } else if (datasetInfo?.clauses_text) {
      setSelection({ type: "clauses" });
    } else {
      setSelection({ type: "manifest" });
    }
    setActiveFileRel("");
    setFileContent("");
  }, [wsId, skillId, datasetInfo?.exists]);

  useEffect(() => {
    setActiveFileRel("");
    setFileContent("");
  }, [selection]);

  async function loadTaskSubfile(relInDataset: string) {
    setActiveFileRel(relInDataset);
    setFileLoading(true);
    try {
      const base = datasetInfo?.dataset_rel_dir || `datasets/${skillId}`;
      const res = await api.artifactContent(wsId, skillId, `${base}/${relInDataset}`);
      setFileContent(res.binary ? "（二进制文件，不支持文本预览）" : res.content);
    } catch (e: any) {
      setFileContent(`读取文件失败：${e?.message || "未知错误"}`);
    } finally {
      setFileLoading(false);
    }
  }

  if (!datasetInfo) {
    return (
      <div className="section">
        <div className="section-bd" style={{ padding: 28, textAlign: "center", color: "var(--text-muted)" }}>
          正在加载题集与门禁 1 数据...
        </div>
      </div>
    );
  }

  if (!datasetInfo.exists) {
    return (
      <div className="section">
        <div className="section-hd">
          <span>题集与人工门禁 1</span>
        </div>
        <div className="section-bd" style={{ padding: 36, textAlign: "center" }}>
          <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 6 }}>当前技能尚未生成题集</div>
          <div style={{ color: "var(--text-muted)", marginBottom: 16 }}>
            运行自动出题与三探针验题（<code>prepare</code> 或 <code>dataset generate</code>），生成开发集与留出集草案后再审阅锁版。
          </div>
          <div style={{ display: "inline-flex", gap: 8 }}>
            <button className="btn primary" disabled={lockBusy} onClick={() => onTriggerCommand("prepare")}>
              <IconPlay /> 一键准备题集与探针 (prepare)
            </button>
            <button className="btn" disabled={lockBusy} onClick={() => onTriggerCommand("dataset generate")}>
              仅生成题集脚手架
            </button>
          </div>
        </div>
      </div>
    );
  }

  const lockDoc = datasetInfo.dataset_lock || null;
  const manifest = datasetInfo.manifest || {};
  const probes = datasetInfo.probes_summary || {};
  const review = datasetInfo.review || {};
  const totalExec = devExec.length + holdExec.length;
  const totalTrig = (datasetInfo.splits?.dev?.trigger_count || 0) + (datasetInfo.splits?.holdout?.trigger_count || 0);

  const selectedExecTask =
    selection.type === "exec"
      ? (selection.split === "dev" ? devExec : holdExec).find((t) => t.id === selection.id)
      : null;

  return (
    <>
      {/* Stripe-style Unified Gate 1 Metric Band */}
      <div className="metric-band">
        <div className="metric-cell">
          <div className="metric-label">
            <span>人工门禁 1 状态</span>
            <span className={`dot ${!datasetInfo.lock_verified ? "red" : datasetInfo.locked ? "green" : "amber"}`} />
          </div>
          <div
            className="metric-value"
            style={{
              fontSize: 18,
              color: !datasetInfo.lock_verified
                ? "var(--red-fg)"
                : datasetInfo.locked
                  ? "var(--green-fg)"
                  : "var(--amber-fg)",
            }}
          >
            {!datasetInfo.lock_verified ? "哈希锁异常" : datasetInfo.locked ? "已锁版" : "待锁版"}
          </div>
          <div className="metric-sub mono">
            {lockDoc ? `holdout=${String(lockDoc.holdout_sha256 || "—").slice(0, 10)}` : "草案尚未写入哈希锁"}
          </div>
        </div>

        <div className="metric-cell">
          <div className="metric-label">
            <span>执行评测题</span>
            <span className="dot blue" />
          </div>
          <div className="metric-value">{totalExec}</div>
          <div className="metric-sub mono">
            {devExec.length} dev · {holdExec.length} holdout
          </div>
        </div>

        <div className="metric-cell">
          <div className="metric-label">
            <span>触发评测题</span>
            <span className="dot gray" />
          </div>
          <div className="metric-value">{totalTrig}</div>
          <div className="metric-sub mono">
            {datasetInfo.splits?.dev?.trigger_count || 0} dev · {datasetInfo.splits?.holdout?.trigger_count || 0} holdout
          </div>
        </div>

        <div className="metric-cell">
          <div className="metric-label">
            <span>三探针验题</span>
            <span className={`dot ${probes.passed === false ? "orange" : "green"}`} />
          </div>
          <div
            className="metric-value"
            style={{ color: probes.passed === false ? "var(--orange-fg)" : "var(--green-fg)" }}
          >
            {probes.total_tasks != null ? `${probes.passed_tasks ?? 0}/${probes.total_tasks}` : "未运行"}
          </div>
          <div className="metric-sub">
            {manifest.skill_type || "workflow"} · {manifest.goal_mode || "prune"}
          </div>
        </div>
      </div>

      {/* Gate 1 Action Bar */}
      <div className="toolbar-row">
        <div className="toolbar-group">
          <span className="status-inline" style={{ fontSize: 12, color: "var(--text-muted)" }}>
            {datasetInfo.locked ? <IconLock size={13} /> : <IconUnlock size={13} />}
            {datasetInfo.lock_message || "请核对下方题目说明、判据与三探针结果"}
          </span>
        </div>
        <div className="toolbar-group">
          <button className="btn sm" disabled={lockBusy} onClick={() => onTriggerCommand("dataset preflight")}>
            静态预检
          </button>
          {!datasetInfo.locked ? (
            <>
              <button className="btn sm" disabled={lockBusy} onClick={() => onTriggerCommand("prepare")}>
                重跑探针
              </button>
              <button
                className="btn primary sm"
                disabled={lockBusy}
                onClick={() =>
                  onTriggerCommand("dataset lock", review.review_id ? ["--review", review.review_id] : [])
                }
              >
                <IconLock /> 确认锁版
              </button>
            </>
          ) : (
            <button
              className="btn danger sm"
              disabled={lockBusy}
              onClick={() => onTriggerCommand("dataset rotate-holdout")}
            >
              轮转留出集
            </button>
          )}
        </div>
      </div>

      {/* Resizable Split Workbench */}
      <div className="split-pane">
        <div className="pane-left" style={{ width: leftWidth }}>
          <div className="tree-folder root-group" style={{ cursor: "default" }}>
            <span>契约与审题单</span>
          </div>
          <div
            className={`tree-item ${selection.type === "manifest" ? "active" : ""}`}
            onClick={() => setSelection({ type: "manifest" })}
          >
            <span style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <IconFile size={13} /> 题集清单 (manifest)
            </span>
            <span className="tree-size mono">{(manifest.contracts || []).length || 0}</span>
          </div>
          {datasetInfo.clauses_text && (
            <div
              className={`tree-item ${selection.type === "clauses" ? "active" : ""}`}
              onClick={() => setSelection({ type: "clauses" })}
            >
              <span style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <IconFile size={13} /> 条款拆解 (clauses)
              </span>
              <span className="tree-size mono">MD</span>
            </div>
          )}
          {review.review_md && (
            <div
              className={`tree-item ${selection.type === "review" ? "active" : ""}`}
              onClick={() => setSelection({ type: "review" })}
            >
              <span style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <IconFile size={13} /> 审题单 (REVIEW)
              </span>
              <span className="tree-size mono">{review.review_id}</span>
            </div>
          )}

          <div className="tree-folder root-group" style={{ cursor: "default" }}>
            <span>开发集 · dev</span>
            <span className="mono">{devExec.length}</span>
          </div>
          {devTrig.length > 0 && (
            <div
              className={`tree-item ${selection.type === "trigger" && selection.split === "dev" ? "active" : ""}`}
              onClick={() => setSelection({ type: "trigger", split: "dev" })}
            >
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>触发评测 (evals.json)</span>
              <span className="tree-size mono">{devTrig.length} 条</span>
            </div>
          )}
          {devExec.map((t) => (
            <div
              key={`dev-${t.id}`}
              className={`tree-item ${selection.type === "exec" && selection.split === "dev" && selection.id === t.id ? "active" : ""}`}
              onClick={() => setSelection({ type: "exec", split: "dev", id: t.id })}
              title={t.id}
            >
              <span className="mono" style={{ display: "flex", alignItems: "center", gap: 5, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {t.is_key_review && <IconBookmark style={{ color: "var(--amber-fg)" }} />}
                <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{t.id}</span>
              </span>
              {t.probe ? (
                <span style={{ color: t.probe.passed ? "var(--green-fg)" : "var(--orange-fg)" }}>
                  {t.probe.passed ? <IconCheck /> : <IconX />}
                </span>
              ) : (
                <span className="tree-size mono">{t.files.length}f</span>
              )}
            </div>
          ))}

          <div className="tree-folder root-group" style={{ cursor: "default" }}>
            <span>留出集 · holdout</span>
            <span className="mono">{holdExec.length}</span>
          </div>
          {holdTrig.length > 0 && (
            <div
              className={`tree-item ${selection.type === "trigger" && selection.split === "holdout" ? "active" : ""}`}
              onClick={() => setSelection({ type: "trigger", split: "holdout" })}
            >
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>触发评测 (evals.json)</span>
              <span className="tree-size mono">{holdTrig.length} 条</span>
            </div>
          )}
          {holdExec.map((t) => (
            <div
              key={`holdout-${t.id}`}
              className={`tree-item ${selection.type === "exec" && selection.split === "holdout" && selection.id === t.id ? "active" : ""}`}
              onClick={() => setSelection({ type: "exec", split: "holdout", id: t.id })}
              title={t.id}
            >
              <span className="mono" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {t.id}
              </span>
              {t.probe ? (
                <span style={{ color: t.probe.passed ? "var(--green-fg)" : "var(--orange-fg)" }}>
                  {t.probe.passed ? <IconCheck /> : <IconX />}
                </span>
              ) : (
                <span className="tree-size mono">{t.files.length}f</span>
              )}
            </div>
          ))}
        </div>

        <div
          className="pane-resizer"
          onMouseDown={() => {
            draggingRef.current = true;
          }}
        />

        {/* Right Detail View */}
        <div className="pane-right">
          {selection.type === "manifest" && (
            <>
              <div className="section-hd">
                <span>题集清单与契约 (manifest.json)</span>
                <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                  {manifest.skill_type || "workflow"} · {manifest.goal_mode || "prune"} · {manifest.eval_profile || "standard"}
                </span>
              </div>
              <div style={{ padding: "16px 20px", overflowY: "auto", flex: 1, minHeight: 0, display: "flex", flexDirection: "column", gap: 14 }}>
                {Array.isArray(manifest.key_review_tasks) && manifest.key_review_tasks.length > 0 && (
                  <div>
                    <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 12.5 }}>关键代表审阅题 (key_review_tasks)</div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {manifest.key_review_tasks.map((k: string) => (
                        <span key={k} className="badge amber mono">
                          <IconBookmark /> {k}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {Array.isArray(manifest.sibling_competitors) && manifest.sibling_competitors.length > 0 && (
                  <div>
                    <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 12.5 }}>竞争挂载技能 (sibling_competitors)</div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {manifest.sibling_competitors.map((s: string) => (
                        <span key={s} className="badge mono">{s}</span>
                      ))}
                    </div>
                  </div>
                )}

                {Array.isArray(manifest.required_anchors) && manifest.required_anchors.length > 0 && (
                  <div>
                    <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 12.5 }}>
                      必留锚点词条 (required_anchors · {manifest.required_anchors.length})
                    </div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {manifest.required_anchors.map((a: string) => (
                        <span key={a} className="badge mono">{a}</span>
                      ))}
                    </div>
                  </div>
                )}

                {Array.isArray(manifest.contracts) && manifest.contracts.length > 0 && (
                  <div>
                    <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 12.5 }}>
                      判卷契约项 (contracts · {manifest.contracts.length})
                    </div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {manifest.contracts.map((c: string) => (
                        <span key={c} className="badge mono">{c}</span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}

          {selection.type === "clauses" && (
            <>
              <div className="section-hd">
                <span>原版条款拆解与覆盖映射 (clauses.md)</span>
              </div>
              <MarkdownPreview content={datasetInfo.clauses_text || "（暂无 clauses.md）"} />
            </>
          )}

          {selection.type === "review" && (
            <>
              <div className="section-hd">
                <span>自动审题报告 (DATASET_REVIEW.md)</span>
                <span className="badge mono">{review.review_id}</span>
              </div>
              <MarkdownPreview content={review.review_md || "（暂无审题单）"} />
            </>
          )}

          {selection.type === "trigger" && (() => {
            const list = selection.split === "dev" ? devTrig : holdTrig;
            const notes = datasetInfo.splits?.[selection.split]?.trigger_notes;
            return (
              <>
                <div className="section-hd">
                  <span>{selection.split} 触发评测用例 (evals.json)</span>
                  <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>{list.length} 条</span>
                </div>
                <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
                  {notes && (
                    <div className="banner amber" style={{ margin: 12 }}>
                      <span>{notes}</span>
                    </div>
                  )}
                  <table>
                    <thead>
                      <tr>
                        <th style={{ width: 120 }}>用例 ID</th>
                        <th style={{ width: 150 }}>预期触发技能</th>
                        <th>用户输入 Prompt</th>
                      </tr>
                    </thead>
                    <tbody>
                      {list.map((item: any, idx: number) => {
                        const expectTarget = item.expected_skill === skillId || item.should_trigger === true;
                        return (
                          <tr key={item.id || idx}>
                            <td className="mono" style={{ fontWeight: 600 }}>{item.id || `#${idx + 1}`}</td>
                            <td>
                              <span className="status-inline mono">
                                <span className={`dot ${expectTarget ? "green" : "gray"}`} />
                                {item.expected_skill ?? (item.should_trigger ? skillId : "不触发")}
                              </span>
                            </td>
                            <td style={{ color: "var(--text-secondary)" }}>{item.prompt || item.query || "—"}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            );
          })()}

          {selection.type === "exec" && selectedExecTask && (
            <>
              <div className="section-hd" style={{ flexWrap: "wrap", gap: 8 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                  <span className="mono" style={{ fontWeight: 600 }}>{selectedExecTask.id}</span>
                  <span className="badge mono">{selectedExecTask.split}</span>
                  {selectedExecTask.is_key_review && (
                    <span className="badge amber">
                      <IconBookmark /> 关键审阅题
                    </span>
                  )}
                  {selectedExecTask.task_family && (
                    <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                      族: {selectedExecTask.task_family}
                    </span>
                  )}
                </div>
                {selectedExecTask.probe && (
                  <div style={{ display: "flex", gap: 10, alignItems: "center", fontSize: 11.5 }} className="mono">
                    <span className="status-inline">
                      <span className={`dot ${selectedExecTask.probe.noop?.passed ? "green" : "red"}`} />
                      noop
                    </span>
                    <span className="status-inline">
                      <span className={`dot ${selectedExecTask.probe.oracle?.passed ? "green" : "red"}`} />
                      oracle
                    </span>
                    {Array.isArray(selectedExecTask.probe.flawed_samples) &&
                      selectedExecTask.probe.flawed_samples.length > 0 && (
                        <span className="status-inline">
                          <span
                            className={`dot ${
                              selectedExecTask.probe.flawed_samples.every((f: any) => f.passed) ? "green" : "orange"
                            }`}
                          />
                          flawed {selectedExecTask.probe.flawed_samples.filter((f: any) => f.passed).length}/
                          {selectedExecTask.probe.flawed_samples.length}
                        </span>
                      )}
                  </div>
                )}
              </div>

              {/* Clean File Strip: quick primary file tabs + overflow picker */}
              {(() => {
                const allFiles: string[] = selectedExecTask.files || [];
                const priorityOrder = ["instruction.md", "tests/rubric.md", "task.toml", "tests/test.sh", "solution/solve.sh"];
                const shortOf = (rel: string) => rel.split(`${selectedExecTask.id}/`)[1] || rel;
                const primaryFiles = priorityOrder
                  .map((name) => allFiles.find((rel) => shortOf(rel) === name))
                  .filter((x): x is string => Boolean(x));
                const extraFiles = allFiles.filter((rel) => !primaryFiles.includes(rel));
                const activeIsExtra = activeFileRel !== "" && extraFiles.includes(activeFileRel);

                return (
                  <div className="subfile-bar">
                    <div className="subfile-tabs">
                      <button
                        className={`subfile-tab ${activeFileRel === "" ? "active" : ""}`}
                        onClick={() => setActiveFileRel("")}
                      >
                        概览
                      </button>
                      {primaryFiles.map((rel) => (
                        <button
                          key={rel}
                          className={`subfile-tab mono ${activeFileRel === rel ? "active" : ""}`}
                          onClick={() => loadTaskSubfile(rel)}
                        >
                          {shortOf(rel)}
                        </button>
                      ))}
                      {extraFiles.length > 0 && (
                        <select
                          className={`ctrl mono subfile-more ${activeIsExtra ? "active" : ""}`}
                          value={activeIsExtra ? activeFileRel : ""}
                          onChange={(e) => {
                            if (e.target.value) loadTaskSubfile(e.target.value);
                          }}
                        >
                          <option value="">其他文件 ({extraFiles.length})</option>
                          {extraFiles.map((rel) => (
                            <option key={rel} value={rel}>
                              {shortOf(rel)}
                            </option>
                          ))}
                        </select>
                      )}
                    </div>
                    {selectedExecTask.difficulty && (
                      <span className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)", flexShrink: 0 }}>
                        难度: {selectedExecTask.difficulty}
                      </span>
                    )}
                  </div>
                );
              })()}

              {activeFileRel === "" ? (
                <div style={{ overflowY: "auto", flex: 1, minHeight: 0, padding: "14px 20px", display: "flex", flexDirection: "column", gap: 16 }}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 12.5, marginBottom: 6, color: "var(--text-muted)" }}>
                      用户请求说明 (instruction.md)
                    </div>
                    <div style={{ border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", background: "var(--bg)" }}>
                      <MarkdownPreview content={selectedExecTask.instruction || "（未找到 instruction.md）"} />
                    </div>
                  </div>

                  {selectedExecTask.rubric && (
                    <div>
                      <div style={{ fontWeight: 600, fontSize: 12.5, marginBottom: 6, color: "var(--text-muted)" }}>
                        评审要点 (tests/rubric.md)
                      </div>
                      <div style={{ border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", background: "var(--bg)" }}>
                        <MarkdownPreview content={selectedExecTask.rubric} />
                      </div>
                    </div>
                  )}

                  {selectedExecTask.flawed_cases?.length > 0 && (
                    <div>
                      <div style={{ fontWeight: 600, fontSize: 12.5, marginBottom: 6, color: "var(--text-muted)" }}>
                        错误解校准样本 ({selectedExecTask.flawed_cases.length})
                      </div>
                      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                        {selectedExecTask.flawed_cases.map((fc: string) => (
                          <span key={fc} className="badge mono">{fc}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : fileLoading ? (
                <div style={{ padding: 24, color: "var(--text-muted)" }}>正在加载 {activeFileRel}...</div>
              ) : activeFileRel.toLowerCase().endsWith(".md") ? (
                <MarkdownPreview content={fileContent} />
              ) : (
                <pre className="code-pre">{fileContent}</pre>
              )}
            </>
          )}
        </div>
      </div>
    </>
  );
}
