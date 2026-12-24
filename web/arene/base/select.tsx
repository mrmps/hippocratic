"use client"

import { use, type CSSProperties, type ReactNode } from "react"
import { Select as SelectPrimitive } from "@base-ui/react/select"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"
import { clsx } from "clsx"
import { CheckIcon } from "@phosphor-icons/react/dist/csr/Check"
import { CaretDownIcon } from "@phosphor-icons/react/dist/csr/CaretDown"
import { CaretUpIcon } from "@phosphor-icons/react/dist/csr/CaretUp"

import { FieldStateContext, isInvalid } from "../lib/field-state"
import { menuParts } from "../lib/menu-styles"
import { stateStyles } from "../lib/state-styles"
import { popupSlide, states } from "../theme/states"
import { color, duration, ease, layer, leading, radius, space, text } from "../theme/tokens.stylex"

const triggerBorder = 1

const styles = stylex.create({
  trigger: {
    display: "flex",
    width: "fit-content",
    alignItems: "center",
    justifyContent: "space-between",
    gap: space.s1_5,
    whiteSpace: "nowrap",
    borderRadius: radius.lg,
    borderWidth: triggerBorder,
    borderStyle: "solid",
    paddingInlineStart: space.s2_5,
    paddingInlineEnd: space.s2,
    paddingBlock: space.s1,
    fontSize: text.sm,
    lineHeight: leading.sm,
    color: color.foreground,
    userSelect: "none",
    transitionProperty: "color, background-color, border-color, box-shadow",
    transitionDuration: duration.color,
    transitionTimingFunction: ease.standard,
    "--arene-icon-size": space.s4,
  },
  triggerPlaceholder: { color: color.mutedForeground },
  value: {
    display: "block",
    flexGrow: 1,
    minWidth: 0,
    overflow: "hidden",
    textOverflow: "ellipsis",
    textAlign: "start",
  },
  icon: { display: "flex", color: color.mutedForeground },
  content: {
    position: "relative",
    zIndex: layer.popup,
    display: "flex",
    flexDirection: "column",
    width: "var(--anchor-width)",
    minWidth: "9rem",
    maxHeight: "var(--available-height)",
    overflow: "hidden",
    "--arene-popup-radius": radius.lg,
    borderRadius: "var(--arene-popup-radius)",
    transformOrigin: "var(--transform-origin)",
    transitionProperty: "opacity, transform",
    transitionDuration: {
      default: duration.fade,
      "@media (prefers-reduced-motion: reduce)": "0s",
    },
    transitionTimingFunction: ease.standard,
  },
  contentOverTrigger: { "--arene-select-trigger-edge": `${triggerBorder}px` },
  textInset: {
    paddingInlineStart: `calc(${space.s1_5} + var(--arene-select-trigger-edge, 0px))`,
  },
  list: { minHeight: 0 },
  scrollArrow: {
    position: "absolute",
    insetInline: 0,
    zIndex: layer.overlay,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    paddingBlock: space.s1,
    backgroundColor: color.surfaceContainerHigh,
    "--arene-icon-size": space.s4,
  },
  scrollUp: { top: 0 },
  scrollDown: { bottom: 0 },
  group: { padding: space.s1, scrollMarginTop: space.s1, scrollMarginBottom: space.s1 },
  itemText: {
    display: "flex",
    flexGrow: 1,
    flexShrink: 0,
    alignItems: "center",
    gap: space.s2,
    whiteSpace: "nowrap",
  },
  separator: { height: 1, backgroundColor: color.border },
})

const sizes = stylex.create({
  default: { height: space.s8 },
  sm: {
    height: space.s7,
    borderRadius: radius.md,
    fontSize: text.compact,
    lineHeight: leading.compact,
    "--arene-icon-size": space.s3_5,
  },
})

const selectStyles = {
  trigger: [styles.trigger, states.focusRing, states.fieldSurface],
  triggerPlaceholder: styles.triggerPlaceholder,
  triggerDisabled: states.disabled,
  invalid: states.invalidRing,
  sizes,
  content: [states.popupSurface, styles.content],
  item: [menuParts.item, states.popupItem, menuParts.indicatorItem, styles.textInset],
  itemHighlighted: states.itemHighlight,
  itemDisabled: states.disabled,
  label: [menuParts.label, styles.textInset],
  separator: styles.separator,
}

type SelectSize = keyof typeof sizes

const slideStyles = stylex.create({ none: { transform: "none" } })

const slide = { ...popupSlide, none: slideStyles.none }

type Overrides = { xstyle?: StyleXStyles; className?: string }

type StateOverrides = Overrides & { style?: CSSProperties }

type SelectProps<Value, Multiple extends boolean | undefined = false> = SelectPrimitive.Root.Props<
  Value,
  Multiple
>

function Select<Value, Multiple extends boolean | undefined = false>(
  props: SelectProps<Value, Multiple>,
) {
  return <SelectPrimitive.Root {...props} />
}

type SelectGroupProps = Omit<SelectPrimitive.Group.Props, "className" | "style"> & StateOverrides

function SelectGroup({ xstyle, className, style, ...props }: SelectGroupProps) {
  const sx = stylex.props(styles.group, xstyle)
  return (
    <SelectPrimitive.Group
      data-slot="select-group"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    />
  )
}

type SelectValueProps = Omit<SelectPrimitive.Value.Props, "className" | "style"> & StateOverrides

function SelectValue({ xstyle, className, style, ...props }: SelectValueProps) {
  const sx = stylex.props(styles.value, xstyle)
  return (
    <SelectPrimitive.Value
      data-slot="select-value"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    />
  )
}

type SelectTriggerProps = Omit<SelectPrimitive.Trigger.Props, "className" | "style"> &
  StateOverrides & {
    size?: SelectSize
    icon?: ReactNode
  }

function SelectTrigger({
  xstyle,
  style,
  className,
  size = "default",
  icon = <CaretDownIcon aria-hidden="true" />,
  "aria-invalid": ariaInvalid,
  children,
  ...props
}: SelectTriggerProps) {
  const fieldState = use(FieldStateContext)
  return (
    <SelectPrimitive.Trigger
      data-slot="select-trigger"
      data-size={size}
      aria-invalid={ariaInvalid}
      {...props}
      {...stateStyles(
        (state) => [
          styles.trigger,
          states.focusRing,
          states.fieldSurface,
          sizes[size],
          state.placeholder && styles.triggerPlaceholder,
          isInvalid(ariaInvalid, state, fieldState) && states.invalidRing,
          state.disabled && states.disabled,
          xstyle,
        ],
        { className, style, hook: "arene-icons" },
      )}
    >
      {children}
      {icon != null && (
        <SelectPrimitive.Icon data-slot="select-trigger-icon" {...stylex.props(styles.icon)}>
          {icon}
        </SelectPrimitive.Icon>
      )}
    </SelectPrimitive.Trigger>
  )
}

type SelectContentProps = Omit<SelectPrimitive.Popup.Props, "className" | "style"> &
  Pick<
    SelectPrimitive.Positioner.Props,
    "align" | "alignOffset" | "side" | "sideOffset" | "alignItemWithTrigger"
  > &
  StateOverrides

function SelectContent({
  xstyle,
  style,
  className,
  children,
  side = "bottom",
  sideOffset = 4,
  align = "center",
  alignOffset = 0,
  alignItemWithTrigger = true,
  ...props
}: SelectContentProps) {
  return (
    <SelectPrimitive.Portal>
      <SelectPrimitive.Positioner
        side={side}
        sideOffset={sideOffset}
        align={align}
        alignOffset={alignOffset}
        alignItemWithTrigger={alignItemWithTrigger}
        {...stylex.props(states.positioner)}
      >
        <SelectPrimitive.Popup
          data-slot="select-content"
          {...props}
          {...stateStyles(
            (state) => [
              states.popupSurface,
              styles.content,
              state.side === "none" && styles.contentOverTrigger,
              (state.transitionStatus === "starting" || state.transitionStatus === "ending") &&
                states.transparent,
              (state.transitionStatus === "starting" || state.transitionStatus === "ending") &&
                slide[state.side],
              state.transitionStatus === "ending" && states.popupExit,
              xstyle,
            ],
            { className, style },
          )}
        >
          <SelectScrollUpButton />
          <SelectPrimitive.List data-slot="select-list" {...stylex.props(styles.list)}>
            {children}
          </SelectPrimitive.List>
          <SelectScrollDownButton />
        </SelectPrimitive.Popup>
      </SelectPrimitive.Positioner>
    </SelectPrimitive.Portal>
  )
}

type SelectLabelProps = Omit<SelectPrimitive.GroupLabel.Props, "className" | "style"> &
  StateOverrides

function SelectLabel({ xstyle, className, style, ...props }: SelectLabelProps) {
  const sx = stylex.props(menuParts.label, styles.textInset, xstyle)
  return (
    <SelectPrimitive.GroupLabel
      data-slot="select-label"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    />
  )
}

type SelectItemProps = Omit<SelectPrimitive.Item.Props, "className" | "style"> & StateOverrides

function SelectItem({ xstyle, style, className, children, ...props }: SelectItemProps) {
  return (
    <SelectPrimitive.Item
      data-slot="select-item"
      {...props}
      {...stateStyles(
        (state) => [
          menuParts.item,
          states.popupItem,
          menuParts.indicatorItem,
          styles.textInset,
          state.highlighted && states.itemHighlight,
          state.disabled && states.disabled,
          xstyle,
        ],
        { className, style, hook: "arene-icons" },
      )}
    >
      <SelectPrimitive.ItemText data-slot="select-item-text" {...stylex.props(styles.itemText)}>
        {children}
      </SelectPrimitive.ItemText>
      <SelectPrimitive.ItemIndicator
        render={<span data-slot="select-item-indicator" {...stylex.props(menuParts.indicator)} />}
      >
        <CheckIcon aria-hidden="true" />
      </SelectPrimitive.ItemIndicator>
    </SelectPrimitive.Item>
  )
}

type SelectSeparatorProps = Omit<SelectPrimitive.Separator.Props, "className" | "style"> &
  StateOverrides

function SelectSeparator({ xstyle, className, style, ...props }: SelectSeparatorProps) {
  const sx = stylex.props(styles.separator, xstyle)
  return (
    <SelectPrimitive.Separator
      data-slot="select-separator"
      {...sx}
      {...props}
      className={clsx(sx.className, className)}
      style={{ ...sx.style, ...style }}
    />
  )
}

type SelectScrollUpButtonProps = Omit<SelectPrimitive.ScrollUpArrow.Props, "className" | "style"> &
  StateOverrides

function SelectScrollUpButton({ xstyle, className, style, ...props }: SelectScrollUpButtonProps) {
  const sx = stylex.props(styles.scrollArrow, styles.scrollUp, xstyle)
  return (
    <SelectPrimitive.ScrollUpArrow
      data-slot="select-scroll-up-button"
      {...sx}
      {...props}
      className={clsx("arene-icons", sx.className, className)}
      style={{ ...sx.style, ...style }}
    >
      <CaretUpIcon aria-hidden="true" />
    </SelectPrimitive.ScrollUpArrow>
  )
}

type SelectScrollDownButtonProps = Omit<
  SelectPrimitive.ScrollDownArrow.Props,
  "className" | "style"
> &
  StateOverrides

function SelectScrollDownButton({
  xstyle,
  className,
  style,
  ...props
}: SelectScrollDownButtonProps) {
  const sx = stylex.props(styles.scrollArrow, styles.scrollDown, xstyle)
  return (
    <SelectPrimitive.ScrollDownArrow
      data-slot="select-scroll-down-button"
      {...sx}
      {...props}
      className={clsx("arene-icons", sx.className, className)}
      style={{ ...sx.style, ...style }}
    >
      <CaretDownIcon aria-hidden="true" />
    </SelectPrimitive.ScrollDownArrow>
  )
}

export {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectScrollDownButton,
  SelectScrollUpButton,
  SelectSeparator,
  SelectTrigger,
  SelectValue,
  selectStyles,
  type SelectContentProps,
  type SelectGroupProps,
  type SelectItemProps,
  type SelectLabelProps,
  type SelectProps,
  type SelectScrollDownButtonProps,
  type SelectScrollUpButtonProps,
  type SelectSeparatorProps,
  type SelectSize,
  type SelectTriggerProps,
  type SelectValueProps,
}
