import { useEffect } from "react";
import { layout, prepare, type PreparedText } from "@chenglou/pretext";

const PRETEXT_SELECTOR = "[data-pretext]";

function numericStyle(value: string, fallback = 0) {
  const parsed = Number.parseFloat(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

function prepareElement(element: HTMLElement) {
  const style = window.getComputedStyle(element);
  const letterSpacing = style.letterSpacing === "normal" ? 0 : numericStyle(style.letterSpacing);
  return prepare(element.textContent ?? "", style.font, { letterSpacing });
}

/**
 * Keeps selected interface copy measured with Pretext as its container changes.
 *
 * CSS remains responsible for visual layout. Pretext supplies the exact text
 * block height, avoiding clipped copy and layout jumps in dense dashboard cards.
 */
export function usePretextLayout() {
  useEffect(() => {
    let disposed = false;
    let frame = 0;
    const prepared = new Map<HTMLElement, PreparedText>();

    const relayout = () => {
      window.cancelAnimationFrame(frame);
      frame = window.requestAnimationFrame(() => {
        for (const [element, preparedText] of prepared) {
          if (!element.isConnected) {
            prepared.delete(element);
            resizeObserver.unobserve(element);
            continue;
          }
          const style = window.getComputedStyle(element);
          const lineHeight = numericStyle(style.lineHeight, numericStyle(style.fontSize) * 1.5);
          const horizontalChrome = numericStyle(style.paddingLeft) + numericStyle(style.paddingRight);
          const contentWidth = element.clientWidth - horizontalChrome;
          if (contentWidth <= 0) continue;

          const result = layout(preparedText, contentWidth, lineHeight);
          const verticalChrome = numericStyle(style.paddingTop)
            + numericStyle(style.paddingBottom)
            + numericStyle(style.borderTopWidth)
            + numericStyle(style.borderBottomWidth);
          element.style.setProperty("--pretext-height", `${Math.ceil(result.height + verticalChrome)}px`);
        }
      });
    };

    const register = (root: ParentNode) => {
      const elements = root instanceof HTMLElement && root.matches(PRETEXT_SELECTOR)
        ? [root]
        : Array.from(root.querySelectorAll<HTMLElement>(PRETEXT_SELECTOR));
      for (const element of elements) {
        if (prepared.has(element)) continue;
        prepared.set(element, prepareElement(element));
        resizeObserver.observe(element);
      }
    };

    const reprepareClosest = (node: Node) => {
      const element = node instanceof HTMLElement ? node : node.parentElement;
      const measured = element?.closest<HTMLElement>(PRETEXT_SELECTOR);
      if (measured && prepared.has(measured)) prepared.set(measured, prepareElement(measured));
    };

    const resizeObserver = new ResizeObserver(relayout);
    const documentObserver = new MutationObserver(mutations => {
      for (const mutation of mutations) {
        reprepareClosest(mutation.target);
        for (const node of mutation.addedNodes) {
          if (node instanceof HTMLElement) register(node);
        }
      }
      relayout();
    });

    const initialize = async () => {
      await document.fonts.ready;
      if (disposed) return;
      register(document);
      documentObserver.observe(document.body, { characterData: true, childList: true, subtree: true });
      relayout();
    };

    void initialize();

    return () => {
      disposed = true;
      window.cancelAnimationFrame(frame);
      resizeObserver.disconnect();
      documentObserver.disconnect();
      prepared.clear();
    };
  }, []);
}
