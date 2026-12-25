"use client"

import { useRender } from "@base-ui/react/use-render"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"
import { clsx } from "clsx"

import { isInvalid } from "../lib/field-state"
import { states, status } from "../theme/states"
import {
  color,
  duration,
  ease,
  leading,
  radius,
  shadow,
  space,
  text,
} from "../theme/tokens.stylex"

const primaryHoverBg = `color-mix(in oklab, ${color.primary} 85%, transparent)`

const styles = stylex.create({
  base: {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    width: "fit-content",
    flexShrink: 0,
    whiteSpace: "nowrap",
    overflow: "hidden",
    height: space.s5,
    gap: space.s1,
    paddingInline: space.s2,
    paddingBlock: space.s0_5,
    borderRadius: radius.xl4,
    borderWidth: 1,
    borderStyle: "solid",
    "--arene-border-color": color.transparent,
    fontSize: text.xs,
    lineHeight: leading.xs,
    fontWeight: 500,
    transitionProperty: "color, background-color, border-color, box-shadow",
    transitionDuration: duration.color,
    transitionTimingFunction: ease.standard,
    "--arene-icon-size": space.s3,
  },
  iconStart: { paddingInlineStart: space.s1_5 },
  iconEnd: { paddingInlineEnd: space.s1_5 },
})

const tones = stylex.create({
  default: {
    backgroundColor: { default: color.primary, ":is(a, button):hover": primaryHoverBg },
    color: color.primaryForeground,
  },
  secondary: {
    backgroundColor: { default: color.secondary, ":is(a, button):hover": color.secondaryHoverBg },
    color: color.secondaryForeground,
  },
  destructive: { boxShadow: { default: null, ":focus-visible": shadow.ringInvalid } },
  outline: {
    "--arene-border-color": color.border,
    backgroundColor: { default: color.transparent, ":is(a, button):hover": color.itemHighlightBg },
    color: color.foreground,
  },
  ghost: {
    backgroundColor: { default: color.transparent, ":is(a, button):hover": color.itemHighlightBg },
    color: color.foreground,
  },
  link: {
    color: color.primary,
    textUnderlineOffset: "4px",
    textDecorationLine: { default: "none", ":is(a, button):hover": "underline" },
  },
})

const variants = {
  default: tones.default,
  secondary: tones.secondary,
  destructive: [status.destructive, tones.destructive],
  info: status.info,
  success: status.success,
  warning: status.warning,
  outline: tones.outline,
  ghost: tones.ghost,
  link: tones.link,
}

const badgeStyles = {
  base: [styles.base, states.focusRing],
  variants,
  iconStart: styles.iconStart,
  iconEnd: styles.iconEnd,
  invalid: states.invalidRing,
}

type BadgeVariant = keyof typeof variants

type BadgeProps = useRender.ComponentProps<"span"> & {
  variant?: BadgeVariant
  iconPosition?: "start" | "end" | "both"
  xstyle?: StyleXStyles
}

function Badge({
  variant = "default",
  iconPosition,
  xstyle,
  className,
  style,
  render,
  ...props
}: BadgeProps) {
  const sx = stylex.props(
    styles.base,
    states.focusRing,
    variants[variant] ?? variants.default,
    (iconPosition === "start" || iconPosition === "both") && styles.iconStart,
    (iconPosition === "end" || iconPosition === "both") && styles.iconEnd,
    isInvalid(props["aria-invalid"]) && states.invalidRing,
    xstyle,
  )

  return useRender({
    defaultTagName: "span",
    render,
    props: {
      "data-slot": "badge",
      "data-variant": variant,
      ...sx,
      ...props,
      className: clsx("arene-icons", sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
}

export { Badge, badgeStyles, type BadgeProps, type BadgeVariant }
