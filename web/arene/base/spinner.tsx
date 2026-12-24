"use client"

import { useRender } from "@base-ui/react/use-render"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"
import { clsx } from "clsx"
import { CircleNotchIcon } from "@phosphor-icons/react/dist/csr/CircleNotch"

import { radius, space } from "../theme/tokens.stylex"

const spin = stylex.keyframes({ to: { transform: "rotate(360deg)" } })

const blink = stylex.keyframes({
  "0%": { opacity: 0.25, transform: "scale(0.8)" },
  "40%": { opacity: 1, transform: "scale(1)" },
  "80%": { opacity: 0.25, transform: "scale(0.8)" },
  "100%": { opacity: 0.25, transform: "scale(0.8)" },
})

const styles = stylex.create({
  base: {
    width: `var(--arene-icon-size, ${space.s4})`,
    height: `var(--arene-icon-size, ${space.s4})`,
    flexShrink: 0,
    animationName: spin,
    animationDuration: { default: "1s", "@media (prefers-reduced-motion: reduce)": "3s" },
    animationTimingFunction: "linear",
    animationIterationCount: "infinite",
  },
  ring: {
    display: "inline-block",
    borderRadius: radius.full,
    backgroundImage: "conic-gradient(from 0deg, transparent 15%, currentColor)",
    maskImage: "radial-gradient(farthest-side, transparent 72%, black 75%)",
    animationDuration: { default: "0.8s", "@media (prefers-reduced-motion: reduce)": "3s" },
  },
  dots: {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "space-between",
    animationName: "none",
  },
  dot: {
    width: "26%",
    height: "26%",
    borderRadius: radius.full,
    backgroundColor: "currentColor",
    animationName: blink,
    animationDuration: { default: "1.2s", "@media (prefers-reduced-motion: reduce)": "3s" },
    animationTimingFunction: "ease-in-out",
    animationIterationCount: "infinite",
  },
  dot2: {
    animationDelay: { default: "0.15s", "@media (prefers-reduced-motion: reduce)": "0.375s" },
  },
  dot3: { animationDelay: { default: "0.3s", "@media (prefers-reduced-motion: reduce)": "0.75s" } },
})

const variants = { default: null, ring: styles.ring, dots: styles.dots }

const spinnerStyles = {
  base: styles.base,
  variants,
  dot: styles.dot,
  dotDelays: [null, styles.dot2, styles.dot3],
}

type SpinnerVariant = keyof typeof variants

type SpinnerLabels = { loading: string }

const defaultSpinnerLabels: SpinnerLabels = { loading: "Loading" }

type SpinnerProps = useRender.ComponentProps<"svg"> & {
  variant?: SpinnerVariant
  labels?: Partial<SpinnerLabels>
  xstyle?: StyleXStyles
  className?: string
}

function Spinner({
  variant = "default",
  labels,
  render,
  ref,
  style,
  xstyle,
  className,
  ...props
}: SpinnerProps) {
  const sx = stylex.props(styles.base, variants[variant], xstyle)
  const glyph = variant === "default"
  const { loading } = { ...defaultSpinnerLabels, ...labels }

  return useRender({
    defaultTagName: glyph ? "svg" : "span",
    render: render ?? (glyph ? <CircleNotchIcon /> : undefined),
    ref,
    props: {
      "data-slot": "spinner",
      "data-variant": variant,
      role: "status",
      "aria-label": loading,
      ...(variant === "dots" && {
        children: spinnerStyles.dotDelays.map((delay, index) => (
          <span key={index} {...stylex.props(styles.dot, delay)} />
        )),
      }),
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
}

export {
  defaultSpinnerLabels,
  Spinner,
  spinnerStyles,
  type SpinnerLabels,
  type SpinnerProps,
  type SpinnerVariant,
}
