import {
  Select,
  SelectTrigger,
  SelectContent,
  SelectItem,
  SelectValue,
} from "./generated/base/select";

export function Choice({ label, value, options, onChange }) {
  const items = options.map(([value, label]) => ({ value, label }));
  return (
    <div className="filter-choice">
      <span>{label}</span>
      <Select value={value} items={items} onValueChange={onChange}>
        <SelectTrigger aria-label={label} style={{ width: "100%" }}>
          <SelectValue />
        </SelectTrigger>
        <SelectContent alignItemWithTrigger={false}>
          {items.map((item) => (
            <SelectItem key={item.value} value={item.value}>
              {item.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
