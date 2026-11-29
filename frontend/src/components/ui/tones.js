import { IconInfo, IconCheck, IconAlertTriangle, IconX } from '../icons/index.js';

export const TONES = ['neutral', 'info', 'success', 'warning', 'danger'];

// Default icon per tone (status is never colour alone). Neutral has none.
export const TONE_ICON = {
  neutral: null,
  info: IconInfo,
  success: IconCheck,
  warning: IconAlertTriangle,
  danger: IconX,
};
