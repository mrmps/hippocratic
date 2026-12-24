import * as stylex from "@stylexjs/stylex"

import { color, duration, ease, layer, radius, shadow, space } from "./tokens.stylex"

const invalidBorder = `light-dark(${color.destructive}, color-mix(in oklab, ${color.destructive} 75%, transparent))`
const inputBg = `light-dark(transparent, color-mix(in oklab, ${color.input} 30%, transparent))`
const fieldEdge = "light-dark(oklch(0 0 0 / 10%), oklch(1 0 0 / 8%))"
const keyBottom = "light-dark(oklch(0 0 0 / 1.6%), transparent)"
const readOnlyBg = `light-dark(${color.muted}, ${color.transparent})`

export const states = stylex.create({
  transparent: { opacity: 0 },
  popupTransparent: { opacity: 0, transform: "scale(0.95)" },
  popupSlideTop: { transform: `scale(0.95) translateY(${space.s2})` },
  popupSlideBottom: { transform: `scale(0.95) translateY(calc(-1 * ${space.s2}))` },
  popupSlideLeft: { transform: `scale(0.95) translateX(${space.s2})` },
  popupSlideRight: { transform: `scale(0.95) translateX(calc(-1 * ${space.s2}))` },
  popupExit: {
    transitionDuration: {
      default: duration.fadeExit,
      "@media (prefers-reduced-motion: reduce)": "0s",
    },
    transitionTimingFunction: ease.exit,
  },
  instant: { transitionDuration: "0s" },

  focusRing: {
    borderColor: {
      default: `var(--arene-border-color, ${color.transparent})`,
      ":focus-visible": color.ring,
    },
    boxShadow: { default: null, ":focus-visible": shadow.ring },
    outlineStyle: { default: "none", ":focus-visible": "solid" },
    outlineWidth: 2,
    outlineOffset: 2,
    outlineColor: color.transparent,
  },

  focusWithinRing: {
    borderColor: {
      default: `var(--arene-border-color, ${color.transparent})`,
      ":focus-within": color.ring,
    },
    boxShadow: { default: null, ":focus-within": shadow.ring },
    outlineStyle: { default: "none", ":focus-within": "solid" },
    outlineWidth: 2,
    outlineOffset: 2,
    outlineColor: color.transparent,
  },

  ring: {
    borderColor: color.ring,
    boxShadow: shadow.ring,
    outlineStyle: "solid",
    outlineWidth: 2,
    outlineOffset: 2,
    outlineColor: color.transparent,
  },

  rowFocusRing: {
    boxShadow: { default: null, ":focus-visible": shadow.rowRing },
    outlineStyle: { default: "none", ":focus-visible": "solid" },
    outlineWidth: 2,
    outlineOffset: -2,
    outlineColor: color.transparent,
  },

  invalidRing: {
    borderColor: invalidBorder,
    boxShadow: { default: shadow.ringInvalid, ":focus-visible": shadow.ringInvalid },
  },

  disabled: { opacity: 0.5, pointerEvents: "none" },

  disabledFocusable: { opacity: 0.5, cursor: "not-allowed" },

  popupSurface: {
    backgroundColor: color.surfaceContainerHigh,
    color: color.foreground,
    boxShadow: shadow.popup,
    outlineStyle: "none",
  },

  itemHighlight: {
    backgroundColor: color.itemHighlightBg,
    boxShadow: `inset 0 0 0 1px ${color.itemHighlightRing}`,
  },

  itemHighlightDestructive: {
    backgroundColor: color.destructiveBg,
    boxShadow: `inset 0 0 0 1px color-mix(in oklab, ${color.destructive} 10%, transparent)`,
  },

  key: {
    "--arene-border-color": color.keyEdge,
    backgroundColor: color.surfaceContainerHighest,
    backgroundImage: `linear-gradient(to bottom, ${color.keyTop}, ${keyBottom})`,
    backgroundOrigin: "border-box",
    "--arene-key-surface": shadow.key,
  },

  choice: {
    "--arene-border-color": color.choiceEdge,
    backgroundColor: inputBg,
  },

  choiceHover: {
    "--arene-border-color": {
      default: color.choiceEdge,
      "@media (hover: hover)": { default: color.choiceEdge, ":hover": color.choiceHoverEdge },
    },
  },

  choiceChecked: {
    "--arene-border-color": color.primary,
    backgroundColor: color.primary,
    color: color.primaryForeground,
  },

  keySurface: {
    boxShadow: {
      default: "var(--arene-key-surface)",
      ":focus-visible": `var(--arene-key-surface), ${shadow.ring}`,
    },
  },

  fieldSurface: {
    "--arene-border-color": fieldEdge,
    borderColor: {
      default: "var(--arene-border-color)",
      ":hover": color.fieldHoverEdge,
      ":focus-visible": color.ring,
    },
    backgroundColor: { default: color.fieldBg, ":disabled": color.inputDisabledBg },
    backgroundClip: "padding-box",
    boxShadow: { default: shadow.field, ":focus-visible": `${shadow.field}, ${shadow.fieldFocus}` },
    outlineStyle: { default: "none", ":focus-visible": "solid" },
    outlineWidth: 2,
    outlineOffset: 2,
    outlineColor: color.transparent,
  },

  fieldReadOnly: {
    borderColor: { default: "var(--arene-border-color)", ":focus-visible": color.ring },
    backgroundColor: readOnlyBg,
    boxShadow: shadow.field,
  },

  fieldFocused: {
    borderColor: color.ring,
    boxShadow: `${shadow.field}, ${shadow.fieldFocus}`,
    outlineStyle: "solid",
    outlineWidth: 2,
    outlineOffset: 2,
    outlineColor: color.transparent,
  },

  fieldFocusedInset: {
    "::after": {
      content: "''",
      position: "absolute",
      inset: 0,
      zIndex: layer.overlay,
      borderRadius: "inherit",
      boxShadow: `inset 0 0 0 1px ${color.ring}, inset 0 0 0 3px ${color.fieldHalo}`,
      outlineStyle: "solid",
      outlineWidth: 2,
      outlineOffset: -2,
      outlineColor: color.transparent,
      pointerEvents: "none",
    },
  },

  well: {
    "--arene-well-radius": radius.xl,
    "--arene-well-inset": space.s1,
    borderRadius: "var(--arene-well-radius)",
    padding: "var(--arene-well-inset)",
    backgroundColor: color.well,
    boxShadow: shadow.well,
  },

  wellSm: {
    "--arene-well-radius": radius.lg,
    "--arene-well-inset": space.s0_5,
  },

  wellItem: {
    borderRadius: `max(0px, calc(var(--arene-well-radius, ${radius.xl}) - var(--arene-well-inset, ${space.s1})))`,
  },

  wellKey: {
    "--arene-border-color": color.wellKeyEdge,
    backgroundColor: color.surfaceContainerHighest,
    backgroundImage: "none",
    "--arene-key-surface": shadow.wellKey,
  },

  popupItem: {
    borderRadius: `max(0px, calc(var(--arene-popup-radius, ${radius.lg}) - ${space.s1}))`,
  },

  iconTile: {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    flexShrink: 0,
    borderRadius: radius.lg,
    backgroundColor: color.surfaceContainer,
    boxShadow: `0 0 0 1px ${color.border}`,
    color: color.foreground,
  },

  tray: {
    "--arene-tray-radius": radius.xl,
    "--arene-tray-inset": space.s1,
    borderRadius: "var(--arene-tray-radius)",
    padding: "var(--arene-tray-inset)",
    backgroundColor: color.surfaceContainerLowest,
  },

  trayStack: {
    display: "flex",
    flexDirection: "column",
    gap: `var(--arene-tray-inset, ${space.s1})`,
  },

  trayPanel: {
    borderRadius: `max(0px, calc(var(--arene-tray-radius, ${radius.xl}) - var(--arene-tray-inset, ${space.s1})))`,
    backgroundColor: `var(--arene-tray-panel-bg, ${color.surfaceContainer})`,
    boxShadow: shadow.raised,
  },

  trayPanelRim: {
    position: "relative",
    boxShadow: shadow.raisedOuter,
    "::after": {
      content: "''",
      position: "absolute",
      inset: 0,
      zIndex: layer.overlay,
      borderRadius: "inherit",
      boxShadow: shadow.rim,
      pointerEvents: "none",
    },
  },

  trayFooter: {
    position: "relative",
    padding: `var(--arene-tray-spacing, ${space.s3})`,
    paddingBlockStart: `calc(${radius.xl} + var(--arene-tray-spacing, ${space.s3}))`,
    backgroundColor: color.surfaceContainerLowest,
    "::before": {
      content: "''",
      position: "absolute",
      insetInline: 0,
      insetBlockStart: `calc(-1 * ${space.s1})`,
      height: `calc(${radius.xl} + ${space.s1})`,
      borderEndStartRadius: radius.xl,
      borderEndEndRadius: radius.xl,
      backgroundColor: `var(--arene-tray-body-bg, ${color.surfaceContainerHigh})`,
      boxShadow: shadow.raised,
      clipPath: `inset(${space.s1} 0 calc(-1 * ${space.s2}) 0)`,
      pointerEvents: "none",
    },
  },

  srOnly: {
    position: "absolute",
    width: 1,
    height: 1,
    padding: 0,
    margin: -1,
    overflow: "hidden",
    clipPath: "inset(50%)",
    whiteSpace: "nowrap",
    borderWidth: 0,
  },

  positioner: { isolation: "isolate", zIndex: layer.popup, outlineStyle: "none" },
})

export const status = stylex.create({
  info: {
    "--arene-border-color": color.infoBorder,
    backgroundColor: { default: color.infoBg, ":is(a, button):hover": color.infoHoverBg },
    color: color.infoInk,
  },
  success: {
    "--arene-border-color": color.successBorder,
    backgroundColor: { default: color.successBg, ":is(a, button):hover": color.successHoverBg },
    color: color.successInk,
  },
  warning: {
    "--arene-border-color": color.warningBorder,
    backgroundColor: { default: color.warningBg, ":is(a, button):hover": color.warningHoverBg },
    color: color.warningInk,
  },
  tip: {
    "--arene-border-color": color.tipBorder,
    backgroundColor: { default: color.tipBg, ":is(a, button):hover": color.tipHoverBg },
    color: color.tipInk,
  },
  destructive: {
    "--arene-border-color": color.destructiveBorder,
    backgroundColor: {
      default: color.destructiveBg,
      ":is(a, button):hover": color.destructiveHoverBg,
    },
    color: color.destructiveInk,
  },
})

export const popupSlide = {
  top: states.popupSlideTop,
  bottom: states.popupSlideBottom,
  left: states.popupSlideLeft,
  right: states.popupSlideRight,
  "inline-start": states.popupSlideLeft,
  "inline-end": states.popupSlideRight,
}
