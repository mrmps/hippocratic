"use client"

import { createContext } from "react"
import type { AriaAttributes } from "react"
import type { Field } from "@base-ui/react/field"

export const FieldStateContext = createContext<Field.Root.State | null>(null)

type ValidityState = { valid?: boolean | null } | null | undefined

export function isInvalid(
  ariaInvalid: AriaAttributes["aria-invalid"],
  ...validity: ValidityState[]
): boolean {
  if (
    ariaInvalid === true ||
    ariaInvalid === "true" ||
    ariaInvalid === "grammar" ||
    ariaInvalid === "spelling"
  ) {
    return true
  }
  return validity.some((state) => state?.valid === false)
}
