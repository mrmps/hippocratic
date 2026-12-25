let decimal = false;
let complete = false;
let split = false;
let emphasized = false;
export function typePoint() {
  if (!decimal) decimal = true;
}
export function changeStyle() {
  if (decimal && !complete) split = true;
}
export function typeFraction() {
  if (decimal && !complete) {
    complete = true;
    emphasized = !split;
  }
}
export const decimalVisible = () => !complete || emphasized;
