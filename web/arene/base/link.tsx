"use client"

import type { CSSProperties } from "react"
import { useRender } from "@base-ui/react/use-render"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"
import { clsx } from "clsx"
import { ArrowUpRightIcon } from "@phosphor-icons/react/dist/csr/ArrowUpRight"

import { states } from "../theme/states"
import { color, duration, ease, radius, space } from "../theme/tokens.stylex"

const styles = stylex.create({
  base: {
    marginInline: `calc(-1 * ${space.s0_5})`,
    paddingInline: space.s0_5,
    borderRadius: radius.sm,
    cursor: "pointer",
    textUnderlineOffset: "4px",
    transitionProperty: "color, text-decoration-color, box-shadow",
    transitionDuration: duration.color,
    transitionTimingFunction: ease.standard,
    "--arene-icon-size": "0.875em",
  },
  icon: {
    display: "inline-block",
    marginInlineStart: space.s0_5,
    verticalAlign: "-0.125em",
  },
})

const variants = stylex.create({
  default: {
    color: color.foreground,
    textDecorationLine: "underline",
    textDecorationColor: {
      default: `color-mix(in oklab, ${color.foreground} 40%, transparent)`,
      ":hover": color.foreground,
    },
  },
  muted: {
    color: { default: color.mutedForeground, ":hover": color.foreground },
    textDecorationLine: { default: "none", ":hover": "underline" },
  },
})

const linkStyles = { base: [styles.base, states.rowFocusRing], variants, icon: styles.icon }

type LinkVariant = keyof typeof variants

type LinkLabels = { external: string }

const defaultLinkLabels: LinkLabels = { external: "(opens in a new tab)" }

type LinkProps = useRender.ComponentProps<"a"> & {
  variant?: LinkVariant
  external?: boolean
  labels?: Partial<LinkLabels>
  xstyle?: StyleXStyles
  style?: CSSProperties
}

function Link({
  render,
  ref,
  variant = "default",
  external = false,
  labels,
  xstyle,
  className,
  style,
  children,
  ...props
}: LinkProps) {
  const labelText = { ...defaultLinkLabels, ...labels }
  const sx = stylex.props(styles.base, states.rowFocusRing, variants[variant], xstyle)
  return useRender({
    defaultTagName: "a",
    render,
    ref,
    props: {
      "data-slot": "link",
      "data-variant": variant,
      ...(external && { target: "_blank", rel: "noopener noreferrer" }),
      ...sx,
      ...props,
      className: clsx(external && "arene-icons", sx.className, className),
      style: { ...sx.style, ...style },
      children: external ? (
        <>
          {children}
          <ArrowUpRightIcon aria-hidden="true" {...stylex.props(styles.icon)} />
          <span {...stylex.props(states.srOnly)}> {labelText.external}</span>
        </>
      ) : (
        children
      ),
    },
  })
}

export { Link, defaultLinkLabels, linkStyles, type LinkLabels, type LinkProps, type LinkVariant }
