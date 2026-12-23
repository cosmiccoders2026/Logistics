import { useMemo, useState } from 'react';
import {
  Check,
  ChevronDown,
  ChevronRight,
  Copy,
  FileCode2,
  FileText,
  Folder,
  FolderOpen,
  Search,
} from 'lucide-react';
import {
  BACKEND_MODULES,
  GENERATED_DOCS,
  PROJECT_TREE,
  RBAC_ROLES,
  SETUP_COMMANDS,
  type BackendModuleSpec,
  type TreeNode,
} from './data/blueprintData';

type TabKey = 'structure' | 'modules' | 'security' | 'docs' | 'setup';
type ScopeFilter = 'All' | BackendModuleSpec['scope'];

function TreeItem({
  node,
  depth = 0,
  expanded,
  onToggle,
  onSelect,
  selectedPath,
}: {
  node: TreeNode;
  depth?: number;
  expanded: Record<string, boolean>;
  onToggle: (path: string) => void;
  onSelect: (node: TreeNode) => void;
  selectedPath: string;
}) {
  const isDir = node.type === 'dir';
  const hasChildren = Boolean(node.children && node.children.length > 0);
  const isOpen = expanded[node.path] ?? depth < 2;
  const isSelected = selectedPath === node.path;

  return (
    <div>
      <button
        type="button"
        onClick={() => {
          onSelect(node);
          if (hasChildren) onToggle(node.path);
        }}
        style={{ paddingLeft: `${depth * 18 + 12}px` }}
        className={`w-full flex items-center gap-2 py-2 pr-3 text-left text-sm transition-colors rounded-md ${
          isSelected
            ? 'bg-blue-50 text-blue-900 font-medium'
            : 'text-slate-700 hover:bg-slate-100 hover:text-slate-900'
        }`}
      >
        <span className="w-4 h-4 flex items-center justify-center shrink-0 text-slate-400">
          {hasChildren ? (
            isOpen ? (
              <ChevronDown className="w-3.5 h-3.5" />
            ) : (
              <ChevronRight className="w-3.5 h-3.5" />
            )
          ) : null}
        </span>
        {isDir ? (
          isOpen ? (
            <FolderOpen className="w-4 h-4 shrink-0 text-blue-600" />
          ) : (
            <Folder className="w-4 h-4 shrink-0 text-slate-500" />
          )
        ) : node.name.endsWith('.md') ? (
          <FileText className="w-4 h-4 shrink-0 text-slate-400" />
        ) : (
          <FileCode2 className="w-4 h-4 shrink-0 text-slate-400" />
        )}
        <span className="font-mono text-[13px] truncate">{node.name}</span>
      </button>

      {isDir && hasChildren && isOpen && (
        <div>
          {node.children!.map((child) => (
            <TreeItem
              key={child.path}
              node={child}
              depth={depth + 1}
              expanded={expanded}
              onToggle={onToggle}
              onSelect={onSelect}
              selectedPath={selectedPath}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>('structure');
  const [selectedNode, setSelectedNode] = useState<TreeNode>(PROJECT_TREE[1]);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    'TransPorter-Pro/frontend': true,
    'TransPorter-Pro/frontend/src': false,
    'TransPorter-Pro/backend': true,
    'TransPorter-Pro/backend/app': true,
    'TransPorter-Pro/docs': true,
  });
  const [moduleSearch, setModuleSearch] = useState('');
  const [scopeFilter, setScopeFilter] = useState<ScopeFilter>('All');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const toggleNode = (path: string) => {
    setExpanded((prev) => ({ ...prev, [path]: !(prev[path] ?? false) }));
  };

  const filteredModules = useMemo(() => {
    return BACKEND_MODULES.filter((mod) => {
      const matchesScope = scopeFilter === 'All' || mod.scope === scopeFilter;
      const q = moduleSearch.trim().toLowerCase();
      const matchesQuery =
        !q ||
        mod.name.toLowerCase().includes(q) ||
        mod.responsibility.toLowerCase().includes(q) ||
        mod.prefix.toLowerCase().includes(q);
      return matchesScope && matchesQuery;
    });
  }, [moduleSearch, scopeFilter]);

  const copyText = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId((curr) => (curr === id ? null : curr)), 1800);
    } catch {
      setCopiedId(null);
    }
  };

  const navItems: { key: TabKey; label: string }[] = [
    { key: 'structure', label: 'Structure' },
    { key: 'modules', label: 'Modules' },
    { key: 'security', label: 'Isolation & RBAC' },
    { key: 'docs', label: 'Documentation' },
    { key: 'setup', label: 'Setup' },
  ];

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-900">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-20">
        <div className="max-w-[1200px] mx-auto px-6 h-16 flex items-center justify-between gap-8">
          <a
            href="#top"
            onClick={(e) => {
              e.preventDefault();
              setActiveTab('structure');
            }}
            className="font-display text-lg font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0"
          >
            TransPorter Pro
          </a>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
            {navItems.map((item) => (
              <button
                key={item.key}
                type="button"
                onClick={() => setActiveTab(item.key)}
                className={`py-1 whitespace-nowrap shrink-0 transition-colors border-b-2 ${
                  activeTab === item.key
                    ? 'text-slate-900 border-blue-600'
                    : 'border-transparent hover:text-slate-900'
                }`}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <button
            type="button"
            onClick={() => setActiveTab('setup')}
            className="px-4 py-2 text-xs font-semibold text-white bg-slate-900 rounded-md hover:bg-slate-800 transition-colors whitespace-nowrap shrink-0"
          >
            Run Commands
          </button>
        </div>
      </header>

      <main id="top" className="max-w-[1200px] mx-auto px-6 py-10 space-y-10">
        <section className="space-y-4">
          <p className="text-xs font-medium text-slate-500">
            Modular Monolith Foundation · 3 Operating Branches · React, FastAPI, PostgreSQL &amp; Redis
          </p>
          <h1 className="text-[clamp(2rem,3.6vw,2.75rem)] font-bold tracking-tight text-slate-900 leading-tight max-w-3xl">
            Architecture foundation for multi-branch logistics and fleet operations
          </h1>
          <p className="text-[15px] leading-relaxed text-slate-600 max-w-2xl">
            Separated frontend and FastAPI modular monolith scaffolded inside{' '}
            <span className="font-mono text-[13px] text-slate-800">TransPorter-Pro/</span> with
            logical branch-level data isolation, versioned <span className="font-mono text-[13px]">/api/v1/</span>{' '}
            boundaries, Alembic migration setup, and standalone worker architecture.
          </p>
        </section>

        <section className="grid grid-cols-2 lg:grid-cols-4 border border-slate-200 bg-white rounded-lg divide-y lg:divide-y-0 lg:divide-x divide-slate-200">
          <div className="p-5">
            <div className="text-xs text-slate-500">Backend Modules</div>
            <div className="mt-1 font-display text-2xl font-semibold tabular-nums text-slate-900">13</div>
            <div className="mt-1 text-xs text-slate-500">Isolated vertical slices</div>
          </div>
          <div className="p-5">
            <div className="text-xs text-slate-500">Operating Branches</div>
            <div className="mt-1 font-display text-2xl font-semibold tabular-nums text-slate-900">3</div>
            <div className="mt-1 text-xs text-slate-500">North · Central · South</div>
          </div>
          <div className="p-5">
            <div className="text-xs text-slate-500">Architecture Docs</div>
            <div className="mt-1 font-display text-2xl font-semibold tabular-nums text-slate-900">7</div>
            <div className="mt-1 text-xs text-slate-500">README &amp; specs in docs/</div>
          </div>
          <div className="p-5">
            <div className="text-xs text-slate-500">API Version</div>
            <div className="mt-1 font-mono text-2xl font-semibold tabular-nums text-slate-900">/v1</div>
            <div className="mt-1 text-xs text-slate-500">Strict router prefixing</div>
          </div>
        </section>

        <div className="md:hidden flex items-center gap-1 overflow-x-auto pb-1">
          {navItems.map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => setActiveTab(item.key)}
              className={`px-3 py-2 text-xs font-medium rounded-md whitespace-nowrap shrink-0 transition-colors ${
                activeTab === item.key
                  ? 'bg-slate-900 text-white'
                  : 'bg-white border border-slate-200 text-slate-600'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {activeTab === 'structure' && (
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-7 bg-white border border-slate-200 rounded-lg p-4">
              <div className="flex items-center justify-between px-2 pb-3 mb-2 border-b border-slate-100">
                <h2 className="text-sm font-semibold text-slate-900">TransPorter-Pro Directory Tree</h2>
                <button
                  type="button"
                  onClick={() =>
                    setExpanded({
                      'TransPorter-Pro/frontend': true,
                      'TransPorter-Pro/frontend/src': true,
                      'TransPorter-Pro/frontend/src/components': true,
                      'TransPorter-Pro/frontend/src/pages': true,
                      'TransPorter-Pro/backend': true,
                      'TransPorter-Pro/backend/app': true,
                      'TransPorter-Pro/backend/app/core': true,
                      'TransPorter-Pro/backend/app/database': true,
                      'TransPorter-Pro/backend/alembic': true,
                      'TransPorter-Pro/database': true,
                      'TransPorter-Pro/docs': true,
                      'TransPorter-Pro/infrastructure': true,
                    })
                  }
                  className="text-xs font-medium text-blue-600 hover:text-blue-700 whitespace-nowrap"
                >
                  Expand all
                </button>
              </div>
              <div className="max-h-[540px] overflow-y-auto">
                {PROJECT_TREE.map((node) => (
                  <TreeItem
                    key={node.path}
                    node={node}
                    expanded={expanded}
                    onToggle={toggleNode}
                    onSelect={setSelectedNode}
                    selectedPath={selectedNode.path}
                  />
                ))}
              </div>
            </div>

            <aside className="lg:col-span-5 bg-white border border-slate-200 rounded-lg p-6 space-y-5">
              <div className="space-y-1.5">
                <p className="text-xs font-medium text-slate-500">
                  Selected {selectedNode.type === 'dir' ? 'Directory' : 'File'}
                </p>
                <h3 className="font-mono text-sm font-semibold text-slate-900 break-all">
                  {selectedNode.path}
                </h3>
              </div>
              <p className="text-sm leading-relaxed text-slate-600">
                {selectedNode.purpose ||
                  'Reserved structural boundary established for clean module separation. Ready for feature implementation without reorganizing imports.'}
              </p>

              <div className="pt-4 border-t border-slate-100 space-y-3">
                <h4 className="text-xs font-semibold text-slate-900">Enforced Architectural Rules</h4>
                <ul className="space-y-2 text-sm text-slate-600">
                  <li>One unified FastAPI server serves all three branches.</li>
                  <li>Zero direct SQLAlchemy queries inside API route handlers.</li>
                  <li>All credentials and DB URLs loaded via environment variables.</li>
                  <li>Deterministic optimization engine decoupled from ORM models.</li>
                </ul>
              </div>
            </aside>
          </section>
        )}

        {activeTab === 'modules' && (
          <section className="space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="relative w-full sm:max-w-xs">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={moduleSearch}
                  onChange={(e) => setModuleSearch(e.target.value)}
                  placeholder="Filter modules or routes..."
                  className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-200 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-600/20 focus:border-blue-600"
                />
              </div>
              <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-md overflow-x-auto">
                {(['All', 'Branch-scoped', 'Global', 'Optional', 'Stateless'] as ScopeFilter[]).map(
                  (scope) => (
                    <button
                      key={scope}
                      type="button"
                      onClick={() => setScopeFilter(scope)}
                      className={`px-3 py-1.5 text-xs font-medium rounded whitespace-nowrap shrink-0 transition-colors ${
                        scopeFilter === scope
                          ? 'bg-white text-slate-900 shadow-sm'
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      {scope}
                    </button>
                  ),
                )}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600">
                    <th className="py-3 px-4">Module</th>
                    <th className="py-3 px-4">Route Prefix</th>
                    <th className="py-3 px-4">Data Scope</th>
                    <th className="py-3 px-4">Starter Files</th>
                    <th className="py-3 px-4">Responsibility</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-sm">
                  {filteredModules.map((mod) => (
                    <tr key={mod.name} className="hover:bg-slate-50/70 transition-colors">
                      <td className="py-3 px-4 font-mono text-[13px] font-medium text-slate-900 whitespace-nowrap">
                        {mod.name}
                      </td>
                      <td className="py-3 px-4 font-mono text-[12px] text-slate-600 whitespace-nowrap">
                        {mod.prefix}
                      </td>
                      <td className="py-3 px-4 text-xs text-slate-700 whitespace-nowrap">
                        {mod.scope}
                      </td>
                      <td className="py-3 px-4 font-mono text-[12px] text-slate-500 whitespace-nowrap">
                        {mod.files.join(' · ')}
                      </td>
                      <td className="py-3 px-4 text-slate-600 min-w-[260px]">{mod.responsibility}</td>
                    </tr>
                  ))}
                  {filteredModules.length === 0 && (
                    <tr>
                      <td colSpan={5} className="py-8 text-center text-sm text-slate-500">
                        No backend modules match your current filter.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {activeTab === 'security' && (
          <section className="space-y-8">
            <div className="bg-white border border-slate-200 rounded-lg p-6 space-y-4">
              <h2 className="text-base font-semibold text-slate-900">
                Logical Branch Isolation Flow
              </h2>
              <p className="text-sm text-slate-600 leading-relaxed max-w-3xl">
                Every non-admin request resolves its <span className="font-mono text-[13px]">branch_id</span> strictly
                from the signed JWT claim inside{' '}
                <span className="font-mono text-[13px]">app/core/dependencies.py</span>. Client headers
                like <span className="font-mono text-[13px]">X-Branch-ID</span> are validated for UUID
                format by middleware and honored solely for global{' '}
                <span className="font-mono text-[13px]">super_admin</span> accounts.
              </p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
                <div className="bg-slate-50 rounded-md p-4">
                  <div className="text-xs font-semibold text-slate-900">01. JWT Verification</div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">
                    Extracts user UUID, role, and assigned branch_id from bearer token signed via
                    environment secret.
                  </p>
                </div>
                <div className="bg-slate-50 rounded-md p-4">
                  <div className="text-xs font-semibold text-slate-900">02. RBAC Gate</div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">
                    Route-level require_roles dependency rejects unauthorized actions with HTTP 403
                    before hitting services.
                  </p>
                </div>
                <div className="bg-slate-50 rounded-md p-4">
                  <div className="text-xs font-semibold text-slate-900">03. Scoped Repository</div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">
                    BranchScopedMixin enforces indexed branch_id foreign keys across operational
                    PostgreSQL tables.
                  </p>
                </div>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600">
                    <th className="py-3 px-4">Role</th>
                    <th className="py-3 px-4">Branch Scope</th>
                    <th className="py-3 px-4">Baseline Permissions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-sm">
                  {RBAC_ROLES.map((item) => (
                    <tr key={item.role} className="hover:bg-slate-50/70 transition-colors">
                      <td className="py-3 px-4 font-mono text-[13px] font-medium text-slate-900 whitespace-nowrap">
                        {item.role}
                      </td>
                      <td className="py-3 px-4 text-xs text-slate-700 whitespace-nowrap">
                        {item.scope}
                      </td>
                      <td className="py-3 px-4 text-slate-600">{item.permissions}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {activeTab === 'docs' && (
          <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {GENERATED_DOCS.map((doc) => (
              <article
                key={doc.path}
                className="bg-white border border-slate-200 rounded-lg p-6 space-y-3"
              >
                <div className="font-mono text-xs text-blue-700">{doc.path}</div>
                <h2 className="text-base font-semibold text-slate-900">{doc.title}</h2>
                <p className="text-sm leading-relaxed text-slate-600">{doc.summary}</p>
                <ul className="pt-2 border-t border-slate-100 space-y-1.5 text-xs text-slate-600">
                  {doc.highlights.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
              </article>
            ))}
          </section>
        )}

        {activeTab === 'setup' && (
          <section className="space-y-4">
            {SETUP_COMMANDS.map((block) => (
              <div
                key={block.id}
                className="bg-white border border-slate-200 rounded-lg overflow-hidden"
              >
                <div className="px-5 py-4 flex items-start justify-between gap-4 border-b border-slate-100">
                  <div>
                    <h2 className="text-sm font-semibold text-slate-900">{block.title}</h2>
                    <p className="mt-0.5 text-xs text-slate-500">{block.subtitle}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => copyText(block.id, block.command)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-md transition-colors whitespace-nowrap shrink-0"
                  >
                    {copiedId === block.id ? (
                      <>
                        <Check className="w-3.5 h-3.5 text-emerald-700" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="w-3.5 h-3.5" />
                        Copy
                      </>
                    )}
                  </button>
                </div>
                <pre className="p-5 bg-slate-950 text-slate-100 font-mono text-xs leading-relaxed overflow-x-auto">
                  {block.command}
                </pre>
              </div>
            ))}
          </section>
        )}
      </main>
    </div>
  );
}
