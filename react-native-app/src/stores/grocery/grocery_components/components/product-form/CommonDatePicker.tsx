import React from 'react';
import CalendarDatePicker from '../../../../../components/common/CalendarDatePicker';

interface CommonDatePickerProps {
  label: string;
  value?: string;
  onChange: (dateStr: string) => void;
  required?: boolean;
  placeholder?: string;
  minDate?: string;
  maxDate?: string;
  mode?: 'date' | 'month';
}

export const CommonDatePicker: React.FC<CommonDatePickerProps> = ({
  label,
  value,
  onChange,
  required = false,
  placeholder,
  minDate,
  maxDate,
  mode = 'date',
}) => {
  return (
    <CalendarDatePicker
      label={label}
      value={value}
      onChange={onChange}
      required={required}
      placeholder={placeholder}
      minDate={minDate}
      maxDate={maxDate}
      mode={mode}
    />
  );
};
