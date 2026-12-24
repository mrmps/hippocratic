"use client"

import { createContext, use } from "react"
import type { CSSProperties } from "react"
import { Input as InputPrimitive } from "@base-ui/react/input"
import * as stylex from "@stylexjs/stylex"
import type { StyleXStyles } from "@stylexjs/stylex"

import { stateStyles } from "../lib/state-styles"
import { breakpoints } from "../theme/breakpoints.stylex"
import { FieldStateContext, isInvalid } from "../lib/field-state"
import { states } from "../theme/states"
import { color, duration, ease, leading, radius, space, text } from "../theme/tokens.stylex"

const styles = stylex.create({
  base: {
    width: "100%",
    minWidth: 0,
    height: space.s8,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderStyle: "solid",
    paddingInline: space.s2_5,
    paddingBlock: space.s1,
    fontSize: { default: text.base, [breakpoints.md]: text.sm },
    lineHeight: { default: leading.base, [breakpoints.md]: leading.sm },
    color: color.foreground,
    transitionProperty: "color, background-color, border-color, box-shadow",
    transitionDuration: duration.color,
    transitionTimingFunction: ease.standard,
    "::placeholder": { color: color.mutedForeground },
    "::file-selector-button": {
      height: space.s6,
      marginInlineEnd: space.s2,
      borderWidth: 0,
      backgroundColor: color.transparent,
      color: color.foreground,
      fontSize: text.sm,
      lineHeight: leading.sm,
      fontWeight: 500,
    },
  },
  inGroup: {
    height: `calc(${space.s8} - 2px)`,
    flexGrow: 1,
    flexBasis: 0,
    borderWidth: 0,
    borderRadius: 0,
    backgroundColor: { default: color.transparent, ":disabled": color.transparent },
    boxShadow: { default: "none", ":focus-visible": "none" },
    opacity: 1,
  },
  inGroupSm: { height: `calc(${space.s7} - 2px)` },
})

const sizes = stylex.create({
  default: { height: space.s8 },
  sm: {
    height: space.s7,
    borderRadius: radius.md,
    fontSize: { default: text.base, [breakpoints.md]: text.compact },
    lineHeight: { default: leading.base, [breakpoints.md]: leading.compact },
  },
})

type InputSize = keyof typeof sizes

const InputGroupContext = createContext<{
  disabled: boolean
  invalid: boolean
  size?: InputSize
} | null>(null)

const inputStyles = {
  base: [styles.base, states.focusRing, states.fieldSurface],
  sizes,
  readOnly: states.fieldReadOnly,
  invalid: states.invalidRing,
  disabled: states.disabled,
  inGroup: styles.inGroup,
  inGroupSizes: { default: null, sm: styles.inGroupSm },
}

type InputProps = Omit<InputPrimitive.Props, "className" | "style" | "size"> & {
  size?: InputSize
  style?: CSSProperties
  xstyle?: StyleXStyles
  className?: string
}

function Input({
  size: sizeProp = "default",
  disabled,
  "aria-invalid": ariaInvalid,
  xstyle,
  className,
  style,
  ...props
}: InputProps) {
  const fieldState = use(FieldStateContext)
  const group = use(InputGroupContext)
  const size = group?.size ?? sizeProp

  return (
    <InputPrimitive
      data-slot={group ? "input-group-control" : "input"}
      data-size={size}
      {...props}
      disabled={group?.disabled || disabled}
      aria-invalid={group?.invalid || isInvalid(ariaInvalid) || undefined}
      {...stateStyles(
        (state) => [
          styles.base,
          states.focusRing,
          states.fieldSurface,
          sizes[size],
          props.readOnly && !group && states.fieldReadOnly,
          !group && isInvalid(ariaInvalid, state, fieldState) && states.invalidRing,
          state.disabled && !group && states.disabled,
          group && styles.inGroup,
          group && size === "sm" && styles.inGroupSm,
          xstyle,
        ],
        { className, style },
      )}
    />
  )
}

export { Input, InputGroupContext, inputStyles, type InputProps, type InputSize }
