/** Group decimal strings for display without coercing them to a JavaScript number. */
export function grouped(value) {
  if (value == null) return "—";
  const input = String(value);
  const match = /^([+-]?)(\d+)(\.\d+)?$/.exec(input);
  if (!match) return input;
  const [, sign, integer, fraction = ""] = match;
  return sign + integer.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + fraction;
}

/** Use taxonomy names for unlabelled concepts while keeping full QNames in evidence. */
export function conceptName(value) {
  return value.split("}").at(-1).replace(/([a-z])([A-Z])/g, "$1 $2");
}
