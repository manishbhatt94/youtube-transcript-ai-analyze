import {
  createContext,
  useCallback,
  useContext,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { createPortal } from "react-dom";
import type { Passage } from "../api";

type ActiveCitation = { id: string; trigger: HTMLButtonElement; triggerId: string };
type CitationContextValue = {
  activeTriggerId: string | null;
  dialogId: string;
  toggle: (id: string, trigger: HTMLButtonElement, triggerId: string) => void;
};

const CitationContext = createContext<CitationContextValue | null>(null);

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
}

function passageTime(passage: Passage) {
  if (passage.start_seconds === null) return null;
  const start = formatTime(passage.start_seconds);
  return passage.end_seconds === null
    ? start
    : `${start}–${formatTime(passage.end_seconds)}`;
}

export function CitationProvider({
  passages,
  children,
}: {
  passages: Record<string, Passage>;
  children: ReactNode;
}) {
  const [active, setActive] = useState<ActiveCitation | null>(null);
  const dialogId = useId();
  const panelRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  const close = useCallback(
    (restoreFocus: boolean) => {
      if (restoreFocus && active?.trigger.isConnected) {
        active.trigger.focus({ preventScroll: true });
      }
      setActive(null);
    },
    [active],
  );

  function toggle(id: string, trigger: HTMLButtonElement, triggerId: string) {
    if (active?.trigger === trigger) {
      close(true);
    } else if (passages[id]) {
      setActive({ id, trigger, triggerId });
    }
  }

  useLayoutEffect(() => {
    if (!active) return;
    const panel = panelRef.current;
    if (!panel) return;

    function positionPanel() {
      if (!panel || !active) return;
      const anchor = active.trigger.getBoundingClientRect();
      const bounds = panel.getBoundingClientRect();
      const margin = 12;
      const gap = 8;
      const left = Math.max(
        margin,
        Math.min(anchor.left, window.innerWidth - bounds.width - margin),
      );
      const below = anchor.bottom + gap;
      const above = anchor.top - bounds.height - gap;
      const top =
        below + bounds.height <= window.innerHeight - margin
          ? below
          : above >= margin
            ? above
            : Math.max(
                margin,
                Math.min(below, window.innerHeight - bounds.height - margin),
              );
      panel.style.setProperty("--citation-left", `${left}px`);
      panel.style.setProperty("--citation-top", `${top}px`);
    }

    positionPanel();
    closeRef.current?.focus({ preventScroll: true });

    function onPointerDown(event: PointerEvent) {
      const target = event.target;
      if (!(target instanceof Element)) return;
      if (panel?.contains(target) || target.closest("[data-citation-trigger]")) return;
      close(false);
    }

    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        close(true);
      }
    }

    function onFocusIn(event: FocusEvent) {
      const target = event.target;
      if (!(target instanceof Node)) return;
      if (panel?.contains(target) || target === active?.trigger) return;
      close(false);
    }

    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("focusin", onFocusIn);
    window.addEventListener("resize", positionPanel);
    window.addEventListener("scroll", positionPanel, true);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("focusin", onFocusIn);
      window.removeEventListener("resize", positionPanel);
      window.removeEventListener("scroll", positionPanel, true);
    };
  }, [active, close]);

  const passage = active ? passages[active.id] : null;
  const time = passage ? passageTime(passage) : null;

  return (
    <CitationContext.Provider
      value={{ activeTriggerId: active?.triggerId ?? null, dialogId, toggle }}
    >
      {children}
      {active &&
        passage &&
        createPortal(
          <div
            className="citation-popover"
            id={dialogId}
            role="dialog"
            aria-labelledby={`${dialogId}-title`}
            ref={panelRef}
          >
            <div className="citation-popover-heading">
              <div>
                <strong id={`${dialogId}-title`}>Transcript {active.id}</strong>
                {time && <span className="citation-time">{time}</span>}
              </div>
              <button
                ref={closeRef}
                className="citation-close"
                type="button"
                aria-label="Close citation"
                onClick={() => close(true)}
              >
                ×
              </button>
            </div>
            <div className="citation-text" tabIndex={0}>
              {passage.text}
            </div>
          </div>,
          document.body,
        )}
    </CitationContext.Provider>
  );
}

export function CitationReferences({ ids }: { ids: string[] }) {
  return (
    <span className="citation-references">
      {[...new Set(ids)].map((id) => (
        <CitationButton key={id} id={id} />
      ))}
    </span>
  );
}

function CitationButton({ id }: { id: string }) {
  const context = useContext(CitationContext);
  const triggerId = useId();
  if (!context) throw new Error("CitationButton requires CitationProvider");
  const expanded = context.activeTriggerId === triggerId;

  return (
    <button
      className="citation-button"
      type="button"
      data-citation-trigger
      aria-label={`View transcript passage ${id}`}
      aria-haspopup="dialog"
      aria-expanded={expanded}
      aria-controls={expanded ? context.dialogId : undefined}
      onClick={(event) => context.toggle(id, event.currentTarget, triggerId)}
    >
      {id}
    </button>
  );
}
