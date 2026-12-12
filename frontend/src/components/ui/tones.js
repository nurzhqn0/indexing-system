import { IconInfo, IconCheck, IconAlertTriangle, IconX } from '../icons/index.js';

// Default icon per tone (status is never colour alone). Neutral has none.
export const TONE_ICON = {
  neutral: null,
  info: IconInfo,
  success: IconCheck,
  warning: IconAlertTriangle,
  danger: IconX,
};
