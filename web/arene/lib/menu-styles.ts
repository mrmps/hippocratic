import * as stylex from "@stylexjs/stylex"

import { states } from "../theme/states"
import {
  color,
  duration,
  ease,
  layer,
  leading,
  radius,
  shadow,
  space,
  text,
  tracking,
} from "../theme/tokens.stylex"

const popupInset = space.s1

const popupMinWidth = "9rem"

export const menuParts = stylex.create({
  popup: {
    zIndex: layer.popup,
    maxHeight: "var(--available-height)",
    minWidth: `max(${popupMinWidth}, var(--anchor-width, 0px))`,
    overflowX: "hidden",
    overflowY: "auto",
    "--arene-popup-radius": radius.lg,
    borderRadius: "var(--arene-popup-radius)",
    padding: popupInset,
    transformOrigin: "var(--transform-origin)",
    transitionProperty: "opacity, transform",
    transitionDuration: {
      default: duration.fade,
      "@media (prefers-reduced-motion: reduce)": "0s",
    },
    transitionTimingFunction: ease.standard,
  },
  subPopup: {
    width: "auto",
    minWidth: popupMinWidth,
    boxShadow: shadow.popupLifted,
  },
  label: {
    paddingInline: space.s1_5,
    paddingBlock: space.s1,
    fontSize: text.xs,
    lineHeight: leading.xs,
    fontWeight: 500,
    color: color.mutedForeground,
  },
  item: {
    position: "relative",
    display: "flex",
    width: "100%",
    alignItems: "center",
    gap: space.s1_5,
    userSelect: "none",
    paddingInline: space.s1_5,
    paddingBlock: space.s1,
    fontSize: text.sm,
    lineHeight: leading.sm,
    outlineStyle: "none",
    "--arene-icon-size": space.s4,
  },
  inset: { paddingInlineStart: space.s7 },
  destructive: { color: color.destructiveInk },
  indicatorItem: { paddingInlineEnd: space.s8 },
  indicator: {
    pointerEvents: "none",
    position: "absolute",
    insetInlineEnd: space.s2,
    display: "flex",
    width: space.s4,
    height: space.s4,
    alignItems: "center",
    justifyContent: "center",
  },
  chevron: { marginInlineStart: "auto" },
  separator: {
    marginInline: `calc(-1 * ${popupInset})`,
    marginBlock: popupInset,
    height: 1,
    backgroundColor: color.border,
  },
  shortcut: {
    marginInlineStart: "auto",
    fontSize: text.xs,
    lineHeight: leading.xs,
    letterSpacing: tracking.widest,
    color: color.mutedForeground,
  },
})

export const menuStyles = {
  content: [states.popupSurface, menuParts.popup],
  contentExit: states.popupExit,
  subContent: [states.popupSurface, menuParts.popup, menuParts.subPopup],
  label: menuParts.label,
  item: [menuParts.item, states.popupItem],
  itemInset: menuParts.inset,
  itemDestructive: menuParts.destructive,
  itemHighlighted: states.itemHighlight,
  itemHighlightedDestructive: states.itemHighlightDestructive,
  itemDisabled: states.disabled,
  separator: menuParts.separator,
  shortcut: menuParts.shortcut,
}

export function submenuAlignOffset(): number {
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize)
  return -parseFloat(popupInset) * rem
}
