"use client";

import React, { useEffect, useState } from "react";
import { AlertOctagon, Copy, Network, Package, RefreshCw, Users } from "lucide-react";
import type { CollusionGraphResult, CollusionNode } from "@/types/reviewshield";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

function cleanTitle(raw: string): string {
  return (raw || "Product")
    .replace(/^Amazon\.[a-z.]+\s*:\s*Customer reviews\s*:\s*/i, "")
    .replace(/^(Amazon|Flipkart|Myntra|Ajio|Nykaa|Meesho|Croma)[a-z.]*\s*:\s*/i, "")
    .trim();
}

export default function CollusionGraphPanel() {
  const [graph, setGraph] = useState<CollusionGraphResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [hoveredNode, setHoveredNode] = useState<CollusionNode | null>(null);

  const fetchGraph = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/reviews/collusion-graph`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setGraph(await res.json());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : `Unable to load collusion graph from ${API_BASE}.`
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_BASE}/api/reviews/collusion-graph`)
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        if (!cancelled) setGraph(data);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : `Unable to load collusion graph from ${API_BASE}.`
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Normalize spring_layout coordinates [-1, 1] into SVG [60, 740] x [50, 410]
  const width = 800;
  const height = 460;
  const padX = 70;
  const padY = 55;

  const projectNodes = (nodes: CollusionNode[]) => {
    if (nodes.length === 0) return new Map<string, { sx: number; sy: number }>();
    let minX = Infinity,
      maxX = -Infinity,
      minY = Infinity,
      maxY = -Infinity;
    nodes.forEach((n) => {
      minX = Math.min(minX, n.x);
      maxX = Math.max(maxX, n.x);
      minY = Math.min(minY, n.y);
      maxY = Math.max(maxY, n.y);
    });
    const spanX = Math.max(maxX - minX, 0.001);
    const spanY = Math.max(maxY - minY, 0.001);
    const map = new Map<string, { sx: number; sy: number }>();
    nodes.forEach((n) => {
      const sx = padX + ((n.x - minX) / spanX) * (width - padX * 2);
      const sy = padY + ((n.y - minY) / spanY) * (height - padY * 2);
      map.set(n.id, { sx, sy });
    });
    return map;
  };

  const posMap = graph ? projectNodes(graph.nodes) : new Map();

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Cross-Product Reviewer &amp; PR Collusion Network
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            NetworkX bipartite Product–Reviewer topology + TF-IDF cosine similarity (≥ 0.72) exposing coordinated review rings.
          </p>
        </div>
        <button
          type="button"
          onClick={fetchGraph}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/80 hover:bg-slate-700 px-4 py-2 text-xs font-semibold text-slate-200 cursor-pointer self-start"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh Graph
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/35 px-4 py-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {graph && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              { label: "Products in Graph", value: graph.total_products, icon: Package, color: "text-indigo-400" },
              { label: "Tracked Reviewers", value: graph.total_reviewers, icon: Users, color: "text-sky-400" },
              { label: "Bridge Reviewers", value: graph.bridge_reviewers.length, icon: AlertOctagon, color: "text-rose-400" },
              { label: "Template Clones", value: graph.similarity_links, icon: Copy, color: "text-amber-400" },
            ].map((k) => {
              const Icon = k.icon;
              return (
                <div
                  key={k.label}
                  className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4"
                >
                  <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    <span>{k.label}</span>
                    <Icon className={`h-4 w-4 ${k.color}`} />
                  </div>
                  <p className="text-2xl font-bold font-mono text-white mt-2">
                    {k.value}
                  </p>
                </div>
              );
            })}
          </div>

          {/* Interactive SVG Network Topology */}
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-white flex items-center gap-2">
                <Network className="h-4 w-4 text-sky-400" />
                Product–Reviewer Interaction Topology
              </h2>
              <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-300">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rotate-45 bg-indigo-400 inline-block" />
                  Products / Places
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-400 inline-block" />
                  Colluding Bridge Reviewer
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-cyan-400 inline-block" />
                  Single-Product Reviewer
                </span>
              </div>
            </div>

            {graph.nodes.length === 0 ? (
              <p className="text-xs text-slate-400 py-8 text-center">
                Scan at least 2 products using the browser extension to populate the cross-product network graph.
              </p>
            ) : (
              <div className="relative rounded-xl border border-slate-800 bg-slate-950/90 overflow-hidden">
                <svg
                  viewBox={`0 0 ${width} ${height}`}
                  className="w-full h-auto max-h-[480px]"
                >
                  {graph.edges.map((e, idx) => {
                    const s = posMap.get(e.source);
                    const t = posMap.get(e.target);
                    if (!s || !t) return null;
                    const isDec = e.prediction.toLowerCase() === "deceptive";
                    return (
                      <line
                        key={`${e.source}-${e.target}-${idx}`}
                        x1={s.sx}
                        y1={s.sy}
                        x2={t.sx}
                        y2={t.sy}
                        stroke={isDec ? "rgba(251, 113, 133, 0.35)" : "rgba(148, 163, 184, 0.25)"}
                        strokeWidth={1.3}
                      />
                    );
                  })}

                  {graph.nodes.map((node) => {
                    const p = posMap.get(node.id);
                    if (!p) return null;
                    const isProduct = node.type === "product";
                    const isBridge = node.type === "reviewer" && node.suspicious;
                    const label = cleanTitle(node.label).slice(0, 20);

                    return (
                      <g
                        key={node.id}
                        transform={`translate(${p.sx}, ${p.sy})`}
                        onMouseEnter={() => setHoveredNode(node)}
                        onMouseLeave={() => setHoveredNode(null)}
                        className="cursor-pointer"
                      >
                        {isProduct ? (
                          <polygon
                            points="0,-10 10,0 0,10 -10,0"
                            fill="#818cf8"
                            stroke="#0f172a"
                            strokeWidth={2}
                          />
                        ) : (
                          <circle
                            r={isBridge ? 8 : 5}
                            fill={isBridge ? "#fb7185" : "#22d3ee"}
                            stroke="#0f172a"
                            strokeWidth={1.5}
                          />
                        )}
                        {(isProduct || isBridge) && (
                          <text
                            y={-13}
                            textAnchor="middle"
                            fill="#cbd5e1"
                            fontSize={10}
                            fontFamily="sans-serif"
                          >
                            {label}
                          </text>
                        )}
                      </g>
                    );
                  })}
                </svg>

                {hoveredNode && (
                  <div className="absolute bottom-3 left-3 rounded-xl border border-slate-700 bg-slate-900/95 px-3.5 py-2 text-xs text-slate-200 shadow-lg">
                    <p className="font-semibold text-white">
                      {cleanTitle(hoveredNode.label)}
                    </p>
                    <p className="text-[11px] text-slate-400">
                      {hoveredNode.type === "product"
                        ? "Product / Place"
                        : hoveredNode.suspicious
                        ? "Flagged Bridge Reviewer"
                        : "Single-Product Reviewer"}{" "}
                      · {hoveredNode.degree} connection(s)
                    </p>
                  </div>
                )}
              </div>
            )}
          </section>

          {/* Flagged Bridge Reviewers Table */}
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
            <h3 className="text-base font-semibold text-white mb-3">
              Flagged Multi-Product Bridge Reviewers ({graph.bridge_reviewers.length})
            </h3>
            {graph.bridge_reviewers.length === 0 ? (
              <p className="text-xs text-emerald-300">
                No reviewer overlap detected across scanned products yet.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400">
                      <th className="py-2 pr-4 font-medium">Reviewer Name</th>
                      <th className="py-2 px-3 font-medium">Products Reviewed</th>
                      <th className="py-2 pl-3 font-medium">Connected Products</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {graph.bridge_reviewers.map((b) => (
                      <tr key={b.reviewer_key} className="text-slate-200">
                        <td className="py-2.5 pr-4 font-semibold text-rose-300 whitespace-nowrap">
                          {b.reviewer_name}
                        </td>
                        <td className="py-2.5 px-3 font-mono">{b.product_count}</td>
                        <td className="py-2.5 pl-3 text-slate-300">
                          {b.products.map(cleanTitle).join("  |  ")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
