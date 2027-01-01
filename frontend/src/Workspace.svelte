<script lang="ts">
  import { tick, type Snippet } from "svelte";
  import {
    Link2,
    Layers,
    History,
    Search,
    ChevronRight,
    Moon,
    Sun,
    HardDrive,
    Keyboard,
    X,
    Upload,
  } from "@lucide/svelte";
  import Button from "$lib/Button.svelte";
  import { historyLimit } from "$lib/media";

  let {
    children,
    page,
    navigate,
    count,
    light,
    toggleTheme,
    loading,
    query = $bindable(),
  }: {
    children: Snippet;
    page: "single" | "batch" | "history" | "imx";
    navigate: (page: "single" | "batch" | "history" | "imx") => void;
    count: number;
    light: boolean;
    toggleTheme: () => void;
    loading: boolean;
    query: string;
  } = $props();
  const pages = [
    { id: "single", label: "Single URL", icon: Link2 },
    { id: "batch", label: "Batch URLs", icon: Layers },
    { id: "imx", label: "IMX.to", icon: Upload },
    { id: "history", label: "History", icon: History },
  ] as const;
  let shortcuts: HTMLDialogElement;
  let search = $state<HTMLInputElement>();
  const modifier = /Mac|iPhone|iPad/.test(navigator.platform) ? "⌘" : "Ctrl";
  async function find() {
    if (loading) return;
    if (page !== "history") navigate("history");
    await tick();
    search?.focus();
    search?.select();
  }
  function shortcut(e: KeyboardEvent) {
    if (document.querySelector("dialog[open]") || loading) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      find();
    } else if (
      e.key === "?" &&
      !["INPUT", "TEXTAREA", "SELECT"].includes(
        (e.target as HTMLElement).tagName,
      )
    ) {
      shortcuts.showModal();
    }
  }
</script>

<svelte:window onkeydown={shortcut} />
{#snippet logo()}
  <div class="brand">
    <svg viewBox="0 0 36 36" aria-hidden="true" fill="currentColor">
      {#each Array(12) as _, i}
        <path
          transform={"rotate(" + i * 30 + " 18 18)"}
          d="M17 1h4l-1 10-3 2z"
        />
      {/each}
    </svg>
    <span>Gallery-DL</span>
  </div>
{/snippet}

<div class="workspace">
  <aside>
    {@render logo()}
    <nav aria-label="Workspace">
      <h2>Workspace</h2>
      {#each pages as section}
        <button
          aria-current={page === section.id ? "page" : undefined}
          disabled={loading}
          onclick={() => navigate(section.id)}
        >
          <section.icon />{section.label}
          {#if section.id === "history" && count}<span class="count">
              {count}
            </span>{/if}
        </button>
      {/each}
    </nav>
    <div class="sidebar-bottom">
      <div class="space-y-3 px-3">
        <div class="flex items-center gap-2 font-medium">
          <HardDrive />Local history<span class="ml-auto tabular-nums">
            {count} / {historyLimit}
          </span>
        </div>
        <div class="h-1.5 bg-white/10 rounded-full overflow-hidden">
          <div
            class="bg-white h-full transition-all"
            style:width={(count / historyLimit) * 100 + "%"}
          ></div>
        </div>
        <p class="text-xs text-neutral-400">Saved in this browser</p>
      </div>
      <button class="key-help" onclick={() => shortcuts.showModal()}>
        <Keyboard />Keyboard shortcuts<kbd>?</kbd>
      </button>
    </div>
  </aside>
  <header>
    {@render logo()}
    <div class="breadcrumbs">
      Workspace <ChevronRight /><strong>
        {pages.find((item) => item.id === page)?.label}
      </strong>
    </div>
    {#if page === "history"}
      <label class="field history-search">
        <Search />
        <input
          type="search"
          placeholder="Search history…"
          aria-label="Search history"
          bind:this={search}
          bind:value={query}
        />
      </label>
    {:else}
      <button
        class="search-trigger"
        title="Search history"
        aria-label="Search history"
        disabled={loading}
        onclick={find}
      >
        <Search /><span>Search history…</span><kbd>{modifier}</kbd><kbd>K</kbd>
      </button>
    {/if}
    <Button
      variant="outline"
      size="icon"
      title="Toggle theme"
      onclick={toggleTheme}
    >
      {#if light}<Moon />{:else}<Sun />{/if}
    </Button>
  </header>
  <main>{@render children()}</main>
</div>

<dialog bind:this={shortcuts} aria-label="Keyboard shortcuts" class="max-w-md">
  <div class="flex items-center justify-between mb-3">
    <h2 class="font-semibold">Keyboard shortcuts</h2>
    <Button
      size="icon"
      variant="ghost"
      title="Close shortcuts"
      onclick={() => shortcuts.close()}
    >
      <X />
    </Button>
  </div>
  {#each [["Search history", modifier + " + K"], ["Extract a single URL", "Enter"], ["Previous or next preview", "←   →"], ["Close dialog", "Esc"], ["Keyboard shortcuts", "?"]] as [description, keys]}
    <div class="flex py-3 border-t border-line text-sm items-center">
      {description}<kbd>{keys}</kbd>
    </div>
  {/each}
</dialog>
