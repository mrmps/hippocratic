"use client"

import { createContext, use, type CSSProperties } from "react"
import { Button as ButtonPrimitive } from "@base-ui/react/button"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"

import { Spinner } from "../base/spinner"
import { FieldStateContext, isInvalid } from "../lib/field-state"
import { stateStyles } from "../lib/state-styles"
import { states } from "../theme/states"
import {
  color,
  duration,
  ease,
  layer,
  leading,
  line,
  radius,
  shadow,
  space,
  text,
} from "../theme/tokens.stylex"

const buttonGhostHoverBg = `light-dark(${color.muted}, color-mix(in oklab, ${color.muted} 50%, transparent))`
const buttonDestructiveBg = `color-mix(in oklab, ${color.destructive} 10%, transparent)`
const buttonDestructiveHoverBg = `color-mix(in oklab, ${color.destructive} 16%, transparent)`
const buttonReflection = "oklch(1 0 0 / 10%)"
const keyHoverBg = "light-dark(oklch(0.982 0 0), oklch(0.345 0 0))"
const outlineSeam = `light-dark(${color.keyEdge}, oklch(1 0 0 / 7%))`
const groupInvalidEdge = `light-dark(${color.destructive}, color-mix(in oklab, ${color.destructive} 75%, transparent))`
const groupEdge = `var(--arene-group-edge, var(--arene-border-color, ${color.border}))`
const groupSeam = `var(--arene-group-edge, var(--arene-button-seam, var(--arene-border-color, ${color.border})))`
const groupFocusEdge = `var(--arene-group-focus-edge, ${color.ring})`
const groupFocusRing = `var(--arene-group-focus-ring, ${shadow.ring})`
const groupHighlight = "var(--arene-button-highlight, transparent)"
const groupShadow = `inset 0 var(--arene-group-rim-top) 0 ${groupHighlight}, inset 0 calc(-1 * var(--arene-group-rim-bottom)) 0 ${groupHighlight}, inset var(--arene-group-rim-start) 0 0 ${groupHighlight}, inset calc(-1 * var(--arene-group-rim-end)) 0 0 ${groupHighlight}, 0 1px 0 var(--arene-button-drop, transparent)`

type ButtonGroupOrientation = "horizontal" | "vertical"

const ButtonGroupContext = createContext<{ orientation: ButtonGroupOrientation } | null>(null)

const styles = stylex.create({
  base: {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    whiteSpace: "nowrap",
    flexShrink: 0,
    userSelect: "none",
    borderRadius: "var(--arene-button-radius)",
    borderWidth: 1,
    borderStyle: "solid",
    fontSize: text.sm,
    lineHeight: leading.sm,
    fontWeight: 500,
    transitionProperty: "color, background-color, border-color, box-shadow, opacity, transform",
    transitionDuration: duration.color,
    transitionTimingFunction: ease.standard,
    "--arene-icon-size": space.s4,
    "--arene-button-radius": radius.lg,
  },
  pressable: {
    transform: {
      default: null,
      "@media (hover: hover)": { default: null, ":active": "scale(0.97)" },
    },
  },
  gloss: {
    position: "relative",
    isolation: "isolate",
    "--arene-button-sheen-opacity": { default: 0.5, ":hover": 1 },
    "::before": {
      content: "''",
      position: "absolute",
      inset: -1,
      zIndex: -1,
      borderRadius: "inherit",
      pointerEvents: "none",
      backgroundImage: "linear-gradient(to bottom, var(--arene-button-sheen), transparent)",
      opacity: "var(--arene-button-sheen-opacity)",
      transitionProperty: "opacity",
      transitionDuration: duration.sheen,
      transitionTimingFunction: ease.tactile,
    },
    "::after": {
      content: "''",
      position: "absolute",
      inset: -1,
      zIndex: -1,
      borderRadius: "inherit",
      pointerEvents: "none",
      backgroundImage: `linear-gradient(to bottom, ${buttonReflection} 46%, transparent 54%)`,
      mixBlendMode: "overlay",
    },
  },
  groupInvalid: {
    borderColor: groupInvalidEdge,
    "--arene-group-edge": groupInvalidEdge,
    "--arene-group-focus-edge": groupInvalidEdge,
    "--arene-group-focus-ring": shadow.ringInvalid,
  },
  loading: { position: "relative" },
  loadingContent: { display: "contents", color: color.transparent },
  spinner: { position: "absolute", inset: 0, margin: "auto" },
})

const variantStyles = stylex.create({
  default: {
    backgroundColor: color.primary,
    color: color.primaryForeground,
    boxShadow: {
      default: shadow.buttonPrimary,
      ":focus-visible": `${shadow.buttonPrimary}, ${shadow.ring}`,
    },
    "--arene-border-color": color.buttonPrimaryEdge,
    "--arene-button-sheen": color.buttonPrimarySheen,
    "--arene-button-highlight": color.buttonPrimaryHighlight,
    "--arene-button-drop": color.buttonDrop,
  },
  outline: {
    backgroundColor: { default: color.surfaceContainerHighest, ":hover": keyHoverBg },
    "--arene-button-rim": line.hairline,
    "--arene-button-seam": outlineSeam,
    "--arene-button-highlight": color.keyHighlight,
    "--arene-button-drop": color.keyDrop,
    color: color.foreground,
    "--arene-menu-open-bg": keyHoverBg,
    "--arene-menu-open-fg": color.foreground,
  },
  secondary: {
    "--arene-border-color": color.transparent,
    backgroundColor: { default: color.secondary, ":hover": color.secondaryHoverBg },
    color: color.secondaryForeground,
    "--arene-menu-open-bg": color.secondaryHoverBg,
    "--arene-menu-open-fg": color.secondaryForeground,
  },
  ghost: {
    "--arene-border-color": color.transparent,
    backgroundColor: { default: null, ":hover": buttonGhostHoverBg },
    color: { default: null, ":hover": color.foreground },
    "--arene-menu-open-bg": buttonGhostHoverBg,
    "--arene-menu-open-fg": color.foreground,
  },
  destructive: {
    "--arene-border-color": color.transparent,
    backgroundColor: { default: buttonDestructiveBg, ":hover": buttonDestructiveHoverBg },
    color: color.destructiveInk,
    borderColor: {
      default: color.transparent,
      ":focus-visible": color.destructive,
    },
    "--arene-group-focus-edge": color.destructive,
    "--arene-group-focus-ring": shadow.ringInvalid,
    boxShadow: { default: null, ":focus-visible": shadow.ringInvalid },
    "--arene-menu-open-bg": buttonDestructiveHoverBg,
    "--arene-menu-open-fg": color.destructiveInk,
  },
  link: {
    "--arene-border-color": color.transparent,
    color: color.primary,
    textUnderlineOffset: "4px",
    textDecorationLine: { default: "none", ":hover": "underline" },
  },
})

const variants = {
  default: variantStyles.default,
  outline: [states.key, states.keySurface, variantStyles.outline],
  secondary: variantStyles.secondary,
  ghost: variantStyles.ghost,
  destructive: variantStyles.destructive,
  link: variantStyles.link,
}

const sizes = stylex.create({
  default: { height: space.s8, gap: space.s1_5, paddingInline: space.s2_5 },
  xs: {
    height: space.s6,
    gap: space.s1,
    "--arene-button-radius": radius.md,
    paddingInline: space.s2,
    fontSize: text.xs,
    lineHeight: leading.xs,
    "--arene-icon-size": space.s3,
  },
  sm: {
    height: space.s7,
    gap: space.s1,
    "--arene-button-radius": radius.md,
    paddingInline: space.s2_5,
    fontSize: text.compact,
    lineHeight: leading.compact,
    "--arene-icon-size": space.s3_5,
  },
  lg: { height: space.s9, gap: space.s1_5, paddingInline: space.s2_5 },
  icon: { width: space.s8, height: space.s8 },
  "icon-xs": {
    width: space.s6,
    height: space.s6,
    "--arene-button-radius": radius.md,
    "--arene-icon-size": space.s3,
  },
  "icon-sm": {
    width: space.s7,
    height: space.s7,
    "--arene-button-radius": radius.md,
  },
  "icon-lg": { width: space.s9, height: space.s9 },
})

const iconStart = stylex.create({
  default: { paddingInlineStart: space.s2 },
  xs: { paddingInlineStart: space.s1_5 },
  sm: { paddingInlineStart: space.s1_5 },
  lg: { paddingInlineStart: space.s2_5 },
  icon: {},
  "icon-xs": {},
  "icon-sm": {},
  "icon-lg": {},
})

const iconEnd = stylex.create({
  default: { paddingInlineEnd: space.s2 },
  xs: { paddingInlineEnd: space.s1_5 },
  sm: { paddingInlineEnd: space.s1_5 },
  lg: { paddingInlineEnd: space.s2_5 },
  icon: {},
  "icon-xs": {},
  "icon-sm": {},
  "icon-lg": {},
})

const group = stylex.create({
  horizontal: {
    "--arene-group-lead": { default: "-1px", ":nth-child(1 of [data-slot])": "0px" },
    "--arene-group-rim-top": "var(--arene-button-rim, 1px)",
    "--arene-group-rim-bottom": "var(--arene-button-rim, 0px)",
    "--arene-group-rim-start": {
      default: "0px",
      ":nth-child(1 of [data-slot])": "var(--arene-button-rim, 0px)",
    },
    "--arene-group-rim-end": {
      default: "0px",
      ":nth-last-child(1 of [data-slot])": "var(--arene-button-rim, 0px)",
    },
    position: "relative",
    zIndex: { default: null, ":focus-visible": layer.raised },
    boxShadow: {
      default: groupShadow,
      ":focus-visible": `var(--arene-group-lead) 0 ${groupFocusEdge}, ${groupShadow}, ${groupFocusRing}`,
    },
    borderStartStartRadius: {
      default: 0,
      ":nth-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderEndStartRadius: {
      default: 0,
      ":nth-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderStartEndRadius: {
      default: 0,
      ":nth-last-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderEndEndRadius: {
      default: 0,
      ":nth-last-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderInlineStartWidth: { default: 0, ":nth-child(1 of [data-slot])": 1 },
    "--arene-group-trail": {
      default: groupSeam,
      ":nth-last-child(1 of [data-slot])": groupEdge,
    },
    borderInlineEndColor: {
      default: "var(--arene-group-trail)",
      ":focus-visible": groupFocusEdge,
    },
  },
  vertical: {
    "--arene-group-lead": { default: "-1px", ":nth-child(1 of [data-slot])": "0px" },
    "--arene-group-rim-top": {
      default: "0px",
      ":nth-child(1 of [data-slot])": "var(--arene-button-rim, 1px)",
    },
    "--arene-group-rim-bottom": {
      default: "0px",
      ":nth-last-child(1 of [data-slot])": "var(--arene-button-rim, 0px)",
    },
    "--arene-group-rim-start": "var(--arene-button-rim, 0px)",
    "--arene-group-rim-end": "var(--arene-button-rim, 0px)",
    position: "relative",
    zIndex: { default: null, ":focus-visible": layer.raised },
    boxShadow: {
      default: groupShadow,
      ":focus-visible": `0 var(--arene-group-lead) ${groupFocusEdge}, ${groupShadow}, ${groupFocusRing}`,
    },
    borderStartStartRadius: {
      default: 0,
      ":nth-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderStartEndRadius: {
      default: 0,
      ":nth-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderEndStartRadius: {
      default: 0,
      ":nth-last-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderEndEndRadius: {
      default: 0,
      ":nth-last-child(1 of [data-slot])": "var(--arene-button-radius)",
    },
    borderBlockStartWidth: { default: 0, ":nth-child(1 of [data-slot])": 1 },
    "--arene-group-trail": {
      default: groupSeam,
      ":nth-last-child(1 of [data-slot])": groupEdge,
    },
    borderBlockEndColor: {
      default: "var(--arene-group-trail)",
      ":focus-visible": groupFocusEdge,
    },
  },
})

const buttonStyles = {
  base: [styles.base, states.focusRing],
  pressable: styles.pressable,
  gloss: styles.gloss,
  variants,
  sizes,
  iconStart,
  iconEnd,
  group,
  groupInvalid: styles.groupInvalid,
  disabled: states.disabled,
  disabledFocusable: states.disabledFocusable,
}

type ButtonVariant = keyof typeof variants
type ButtonSize = keyof typeof sizes

type ButtonProps = Omit<ButtonPrimitive.Props, "className" | "style"> & {
  variant?: ButtonVariant
  size?: ButtonSize
  iconPosition?: "start" | "end" | "both"
  loading?: boolean
  xstyle?: StyleXStyles
  className?: string
  style?: CSSProperties
}

function Button({
  variant = "default",
  size = "default",
  iconPosition,
  loading = false,
  disabled = false,
  focusableWhenDisabled = false,
  xstyle,
  className,
  style,
  children,
  ...props
}: ButtonProps) {
  const grouped = use(ButtonGroupContext)
  const fieldState = use(FieldStateContext)
  const glossy = variant === "default"
  const raised = glossy || variant === "outline"
  const invalid = isInvalid(props["aria-invalid"], fieldState)

  return (
    <ButtonPrimitive
      data-slot="button"
      data-variant={variant}
      data-size={size}
      aria-busy={loading || undefined}
      {...props}
      disabled={disabled || loading}
      focusableWhenDisabled={focusableWhenDisabled || loading}
      {...stateStyles(
        (state) => [
          styles.base,
          states.focusRing,
          glossy && styles.gloss,
          !grouped && raised && styles.pressable,
          variants[variant],
          sizes[size],
          (iconPosition === "start" || iconPosition === "both") && iconStart[size],
          (iconPosition === "end" || iconPosition === "both") && iconEnd[size],
          grouped && group[grouped.orientation],
          invalid && [states.invalidRing, styles.groupInvalid],
          loading && styles.loading,
          state.disabled &&
            !loading &&
            (focusableWhenDisabled ? states.disabledFocusable : states.disabled),
          xstyle,
        ],
        { className, style, hook: "arene-icons" },
      )}
    >
      {loading ? (
        <>
          <span {...stylex.props(styles.loadingContent)}>{children}</span>
          <Spinner aria-hidden="true" xstyle={styles.spinner} />
        </>
      ) : (
        children
      )}
    </ButtonPrimitive>
  )
}

export {
  Button,
  ButtonGroupContext,
  buttonStyles,
  type ButtonGroupOrientation,
  type ButtonProps,
  type ButtonSize,
  type ButtonVariant,
}
