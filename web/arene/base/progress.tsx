"use client"

import type { CSSProperties } from "react"
import { Progress as ProgressPrimitive } from "@base-ui/react/progress"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"
import { clsx } from "clsx"

import { stateStyles } from "../lib/state-styles"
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

const sweep = stylex.keyframes({
  from: { insetInlineStart: "-25%" },
  to: { insetInlineStart: "100%" },
})

const pulse = stylex.keyframes({
  "0%": { opacity: 0.35 },
  "50%": { opacity: 1 },
  "100%": { opacity: 0.35 },
})

const styles = stylex.create({
  root: {
    display: "flex",
    flexWrap: "wrap",
    gap: space.s3,
  },
  track: {
    position: "relative",
    display: "flex",
    alignItems: "center",
    width: "100%",
    height: space.s1,
    borderRadius: radius.full,
    backgroundColor: color.muted,
    boxShadow: shadow.groove,
    overflowX: "hidden",
  },
  indicator: {
    height: "100%",
    borderRadius: radius.full,
    backgroundColor: color.primary,
    transitionProperty: "width",
    transitionDuration: {
      default: duration.panel,
      "@media (prefers-reduced-motion: reduce)": "0s",
    },
    transitionTimingFunction: ease.spring,
  },
  indeterminate: {
    position: "relative",
    width: { default: "25%", "@media (prefers-reduced-motion: reduce)": "100%" },
    animationName: { default: sweep, "@media (prefers-reduced-motion: reduce)": pulse },
    animationDuration: { default: "1.2s", "@media (prefers-reduced-motion: reduce)": "2s" },
    animationTimingFunction: {
      default: "linear",
      "@media (prefers-reduced-motion: reduce)": ease.standard,
    },
    animationIterationCount: "infinite",
  },
  label: {
    fontSize: text.sm,
    lineHeight: leading.sm,
    fontWeight: 500,
  },
  value: {
    marginInlineStart: "auto",
    color: color.mutedForeground,
    fontSize: text.sm,
    lineHeight: leading.sm,
    fontVariantNumeric: "tabular-nums",
  },
})

const progressStyles = {
  base: styles.root,
  track: styles.track,
  indicator: styles.indicator,
  indeterminate: styles.indeterminate,
  label: styles.label,
  value: styles.value,
}

type Overrides = { xstyle?: StyleXStyles; className?: string; style?: CSSProperties }

type ProgressProps = Omit<ProgressPrimitive.Root.Props, "className" | "style"> & Overrides

function Progress({ xstyle, className, style, children, ...props }: ProgressProps) {
  const sx = stylex.props(styles.root, xstyle)

  return (
    <ProgressPrimitive.Root
      data-slot="progress"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    >
      {children}
      <ProgressTrack>
        <ProgressIndicator />
      </ProgressTrack>
    </ProgressPrimitive.Root>
  )
}

type ProgressTrackProps = Omit<ProgressPrimitive.Track.Props, "className" | "style"> & Overrides

function ProgressTrack({ xstyle, className, style, ...props }: ProgressTrackProps) {
  const sx = stylex.props(styles.track, xstyle)

  return (
    <ProgressPrimitive.Track
      data-slot="progress-track"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    />
  )
}

type ProgressIndicatorProps = Omit<ProgressPrimitive.Indicator.Props, "className" | "style"> &
  Overrides

function ProgressIndicator({ xstyle, style, className, ...props }: ProgressIndicatorProps) {
  return (
    <ProgressPrimitive.Indicator
      data-slot="progress-indicator"
      {...props}
      {...stateStyles(
        (state) => [
          styles.indicator,
          state.status === "indeterminate" && styles.indeterminate,
          xstyle,
        ],
        { className, style },
      )}
    />
  )
}

type ProgressLabelProps = Omit<ProgressPrimitive.Label.Props, "className" | "style"> & Overrides

function ProgressLabel({ xstyle, className, style, ...props }: ProgressLabelProps) {
  const sx = stylex.props(styles.label, xstyle)

  return (
    <ProgressPrimitive.Label
      data-slot="progress-label"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    />
  )
}

type ProgressValueProps = Omit<ProgressPrimitive.Value.Props, "className" | "style"> & Overrides

function ProgressValue({ xstyle, className, style, ...props }: ProgressValueProps) {
  const sx = stylex.props(styles.value, xstyle)

  return (
    <ProgressPrimitive.Value
      data-slot="progress-value"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    />
  )
}

export {
  Progress,
  ProgressIndicator,
  ProgressLabel,
  ProgressTrack,
  ProgressValue,
  progressStyles,
  type ProgressIndicatorProps,
  type ProgressLabelProps,
  type ProgressProps,
  type ProgressTrackProps,
  type ProgressValueProps,
}
