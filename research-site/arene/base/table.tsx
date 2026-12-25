"use client"

import { createContext, use } from "react"
import type { ComponentProps } from "react"
import { useRender } from "@base-ui/react/use-render"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"
import { clsx } from "clsx"

import { states } from "../theme/states"
import { color, duration, ease, leading, shadow, space, text } from "../theme/tokens.stylex"

type TableSection = "header" | "body" | "footer"

const TableSectionContext = createContext<TableSection>("body")

const styles = stylex.create({
  container: {
    "--arene-table-panel-radius":
      "max(0px, calc(var(--arene-tray-radius) - var(--arene-tray-inset)))",
    position: "relative",
    width: "100%",
    overflowX: "auto",
  },
  table: {
    width: "100%",
    borderCollapse: "separate",
    borderSpacing: 0,
    captionSide: "bottom",
    isolation: "isolate",
    color: color.foreground,
    fontSize: text.sm,
    lineHeight: leading.sm,
    fontVariantNumeric: "tabular-nums",
  },
  body: {
    position: "relative",
    "::before": {
      content: "''",
      position: "absolute",
      inset: 0,
      zIndex: -1,
      borderRadius: "var(--arene-table-panel-radius)",
      backgroundColor: color.surfaceContainer,
      boxShadow: shadow.raised,
      pointerEvents: "none",
    },
  },
  footer: { fontWeight: 500 },
  selectedRow: { "--arene-table-row-bg": color.muted },
  bodyRow: {
    "--arene-table-row-bg": { default: color.transparent, ":hover": color.itemHighlightBg },
    "--arene-table-seam": { default: "1px", ":last-child": "0px" },
    "--arene-table-corner-start": {
      default: "0px",
      ":first-child": "var(--arene-table-panel-radius)",
    },
    "--arene-table-corner-end": {
      default: "0px",
      ":last-child": "var(--arene-table-panel-radius)",
    },
  },
  cell: {
    paddingInline: space.s3,
    paddingBlock: space.s2_5,
    textAlign: "start",
    verticalAlign: "middle",
    whiteSpace: "nowrap",
  },
  bodyCell: {
    backgroundColor: "var(--arene-table-row-bg)",
    borderBlockEndWidth: "var(--arene-table-seam)",
    borderBlockEndStyle: "solid",
    borderBlockEndColor: color.border,
    borderStartStartRadius: { default: null, ":first-child": "var(--arene-table-corner-start)" },
    borderStartEndRadius: { default: null, ":last-child": "var(--arene-table-corner-start)" },
    borderEndStartRadius: { default: null, ":first-child": "var(--arene-table-corner-end)" },
    borderEndEndRadius: { default: null, ":last-child": "var(--arene-table-corner-end)" },
    transitionProperty: "background-color",
    transitionDuration: duration.color,
    transitionTimingFunction: ease.standard,
  },
  head: {
    paddingBlock: space.s2,
    fontSize: text.xs,
    lineHeight: leading.xs,
    fontWeight: 500,
    color: color.mutedForeground,
  },
  rowHead: { fontWeight: 500 },
  caption: {
    paddingInline: space.s3,
    paddingBlockStart: space.s3,
    paddingBlockEnd: space.s2,
    color: color.mutedForeground,
    fontSize: text.xs,
    lineHeight: leading.xs,
    textAlign: "start",
  },
})

const aligns = stylex.create({
  start: { textAlign: "start" },
  center: { textAlign: "center" },
  end: { textAlign: "end" },
})

const tableStyles = {
  container: [states.tray, styles.container],
  table: styles.table,
  body: styles.body,
  footer: styles.footer,
  bodyRow: styles.bodyRow,
  selectedRow: styles.selectedRow,
  cell: styles.cell,
  bodyCell: styles.bodyCell,
  head: styles.head,
  caption: styles.caption,
  aligns,
}

type TableAlign = keyof typeof aligns

type Overrides = { xstyle?: StyleXStyles; className?: string }

type TableProps = useRender.ComponentProps<"table"> &
  Overrides & {
    containerProps?: ComponentProps<"div"> & Overrides
  }

function Table({ render, ref, style, xstyle, className, containerProps, ...props }: TableProps) {
  const {
    xstyle: containerXstyle,
    className: containerClassName,
    style: containerStyle,
    ...containerRest
  } = containerProps ?? {}
  const containerSx = stylex.props(states.tray, styles.container, containerXstyle)
  const sx = stylex.props(styles.table, xstyle)
  const table = useRender({
    defaultTagName: "table",
    render,
    ref,
    props: {
      "data-slot": "table",
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
  return (
    <div
      data-slot="table-container"
      {...containerSx}
      {...containerRest}
      className={clsx(containerSx.className, containerClassName)}
      style={{ ...containerSx.style, ...containerStyle }}
    >
      {table}
    </div>
  )
}

type SectionProps<T extends "thead" | "tbody" | "tfoot"> = useRender.ComponentProps<T> & Overrides

function TableHeader({ render, ref, style, xstyle, className, ...props }: SectionProps<"thead">) {
  const sx = stylex.props(xstyle)
  const element = useRender({
    defaultTagName: "thead",
    render,
    ref,
    props: {
      "data-slot": "table-header",
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
  return <TableSectionContext value="header">{element}</TableSectionContext>
}

function TableBody({ render, ref, style, xstyle, className, ...props }: SectionProps<"tbody">) {
  const sx = stylex.props(styles.body, xstyle)
  const element = useRender({
    defaultTagName: "tbody",
    render,
    ref,
    props: {
      "data-slot": "table-body",
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
  return <TableSectionContext value="body">{element}</TableSectionContext>
}

function TableFooter({ render, ref, style, xstyle, className, ...props }: SectionProps<"tfoot">) {
  const sx = stylex.props(styles.footer, xstyle)
  const element = useRender({
    defaultTagName: "tfoot",
    render,
    ref,
    props: {
      "data-slot": "table-footer",
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
  return <TableSectionContext value="footer">{element}</TableSectionContext>
}

type TableRowProps = useRender.ComponentProps<"tr"> & Overrides & { selected?: boolean }

function TableRow({ selected, render, ref, style, xstyle, className, ...props }: TableRowProps) {
  const section = use(TableSectionContext)
  const sx = stylex.props(
    section === "body" && styles.bodyRow,
    section === "body" && selected && styles.selectedRow,
    xstyle,
  )
  return useRender({
    defaultTagName: "tr",
    render,
    ref,
    props: {
      "data-slot": "table-row",
      "data-selected": selected || undefined,
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
}

type CellProps<T extends "th" | "td"> = Omit<useRender.ComponentProps<T>, "align"> &
  Overrides & {
    align?: TableAlign
  }

function TableHead({
  align = "start",
  render,
  ref,
  style,
  xstyle,
  className,
  ...props
}: CellProps<"th">) {
  const section = use(TableSectionContext)
  const inBody = section === "body"
  const sx = stylex.props(
    styles.cell,
    inBody ? [styles.bodyCell, styles.rowHead] : styles.head,
    aligns[align],
    xstyle,
  )
  return useRender({
    defaultTagName: "th",
    render,
    ref,
    props: {
      "data-slot": "table-head",
      scope: inBody ? "row" : "col",
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
}

function TableCell({
  align = "start",
  render,
  ref,
  style,
  xstyle,
  className,
  ...props
}: CellProps<"td">) {
  const section = use(TableSectionContext)
  const sx = stylex.props(styles.cell, section === "body" && styles.bodyCell, aligns[align], xstyle)
  return useRender({
    defaultTagName: "td",
    render,
    ref,
    props: {
      "data-slot": "table-cell",
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
}

function TableCaption({
  render,
  ref,
  style,
  xstyle,
  className,
  ...props
}: useRender.ComponentProps<"caption"> & Overrides) {
  const sx = stylex.props(styles.caption, xstyle)
  return useRender({
    defaultTagName: "caption",
    render,
    ref,
    props: {
      "data-slot": "table-caption",
      ...sx,
      ...props,
      className: clsx(sx.className, className),
      style: { ...sx.style, ...style },
    },
  })
}

export {
  Table,
  TableBody,
  TableCaption,
  TableCell,
  TableFooter,
  TableHead,
  TableHeader,
  TableRow,
  tableStyles,
  type TableAlign,
  type TableProps,
  type TableRowProps,
}
