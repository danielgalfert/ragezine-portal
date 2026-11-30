import { useId, useMemo } from "react";
import Select from "react-select";

import { SUBMISSION_CATEGORIES } from "../utils/submissionCategories";

export default function CategorySelect({ value, onChange, id, ...selectProps }) {
  const generatedId = useId();
  const options = useMemo(() => SUBMISSION_CATEGORIES.map(([code, label]) => ({ value: code, label })), []);
  const selectedOptions = value.map((code) => options.find((option) => option.value === code)).filter(Boolean);

  return (
    <Select
      {...selectProps}
      inputId={id || generatedId}
      name="categories"
      options={options}
      value={selectedOptions}
      onChange={(selected) => onChange(selected.map((option) => option.value))}
      placeholder="Select all that apply"
      isClearable
      isSearchable
      isMulti
      classNamePrefix="form-select"
    />
  );
}
