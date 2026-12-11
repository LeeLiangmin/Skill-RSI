import { useCallback, useEffect, useState } from "react";
import { api, type DirListResponse } from "./api";
import { IconFolder } from "./Icons";

interface FolderPickerModalProps {
  title: string;
  initialDir?: string;
  highlightPackToml?: boolean;
  onSelect: (path: string) => void;
  onClose: () => void;
}

export function FolderPickerModal({
  title,
  initialDir = "",
  highlightPackToml = false,
  onSelect,
  onClose,
}: FolderPickerModalProps) {
  const [data, setData] = useState<DirListResponse | null>(null);
  const [pathInput, setPathInput] = useState(initialDir);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");

  const loadDir = useCallback(async (target: string) => {
    setLoading(true);
    setErr("");
    try {
      const res = await api.listDirs(target);
      setData(res);
      setPathInput(res.current);
      setFilter("");
    } catch (e: any) {
      setErr(e?.message || "无法读取目录");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDir(initialDir);
  }, [initialDir, loadDir]);

  const dirs = (data?.dirs || []).filter(
    (d) => !filter.trim() || d.name.toLowerCase().includes(filter.trim().toLowerCase())
  );

  return (
    <div className="modal-backdrop" style={{ zIndex: 150 }} onClick={onClose}>
      <div className="modal" style={{ width: 620 }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-hd">
          <span>{title}</span>
          <button className="btn sm" onClick={onClose}>
            关闭
          </button>
        </div>

        <div className="modal-bd" style={{ gap: 8 }}>
          {data?.roots && (
            <div style={{ display: "flex", gap: 5, flexWrap: "wrap" }}>
              {data.roots.map((r) => (
                <button
                  key={r.path}
                  type="button"
                  className={`btn sm ${data.current === r.path ? "primary" : ""}`}
                  onClick={() => loadDir(r.path)}
                >
                  {r.label}
                </button>
              ))}
            </div>
          )}

          <div style={{ display: "flex", gap: 6 }}>
            <button
              type="button"
              className="btn sm"
              disabled={!data?.parent || loading}
              onClick={() => data?.parent && loadDir(data.parent)}
            >
              上一级
            </button>
            <input
              className="ctrl mono"
              style={{ flex: 1, minWidth: 0 }}
              value={pathInput}
              onChange={(e) => setPathInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") loadDir(pathInput);
              }}
            />
            <button type="button" className="btn sm" disabled={loading} onClick={() => loadDir(pathInput)}>
              跳转
            </button>
          </div>

          <input
            className="ctrl"
            placeholder="筛选当前目录下的子文件夹..."
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />

          {err && (
            <div className="banner red" style={{ marginBottom: 0 }}>
              <span>{err}</span>
            </div>
          )}

          <div
            style={{
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-sm)",
              height: 280,
              overflowY: "auto",
              background: "var(--bg)",
            }}
          >
            {loading ? (
              <div style={{ padding: 24, textAlign: "center", color: "var(--text-muted)" }}>读取目录中...</div>
            ) : dirs.length === 0 ? (
              <div style={{ padding: 24, textAlign: "center", color: "var(--text-muted)" }}>
                当前目录下没有子文件夹
              </div>
            ) : (
              dirs.map((d) => (
                <div
                  key={d.path}
                  className="tree-item"
                  style={{
                    padding: "6px 10px",
                    borderBottom: "1px solid var(--border-subtle)",
                    borderRadius: 0,
                  }}
                  onClick={() => loadDir(d.path)}
                >
                  <span style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                    <IconFolder size={14} style={{ color: "var(--text-muted)" }} />
                    <span className="mono" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {d.name}
                    </span>
                    {d.has_pack_toml && <span className="badge green mono">pack.toml</span>}
                  </span>
                  <div style={{ display: "inline-flex", gap: 6, flexShrink: 0 }} onClick={(e) => e.stopPropagation()}>
                    <button type="button" className="btn sm" onClick={() => loadDir(d.path)}>
                      进入
                    </button>
                    <button
                      type="button"
                      className={`btn sm ${highlightPackToml && d.has_pack_toml ? "primary" : ""}`}
                      onClick={() => {
                        onSelect(d.path);
                        onClose();
                      }}
                    >
                      选择
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12, color: "var(--text-muted)" }}>
            <span className="mono" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              当前：{data?.current || "—"}
            </span>
            {data?.has_pack_toml && <span className="badge green mono">含 pack.toml</span>}
          </div>
        </div>

        <div className="modal-ft">
          <button type="button" className="btn" onClick={onClose}>
            取消
          </button>
          <button
            type="button"
            className="btn primary"
            disabled={!data?.current}
            onClick={() => {
              if (data?.current) {
                onSelect(data.current);
                onClose();
              }
            }}
          >
            选择当前目录
          </button>
        </div>
      </div>
    </div>
  );
}
