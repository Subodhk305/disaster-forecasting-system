import { format, formatDistance, formatRelative, differenceInDays } from 'date-fns';

// Date formatters
export const formatDateTime = (timestamp) => {
  if (!timestamp) return 'N/A';
  try {
    return format(new Date(timestamp), 'yyyy-MM-dd HH:mm:ss');
  } catch {
    return 'Invalid Date';
  }
};

export const formatTimeAgo = (timestamp) => {
  if (!timestamp) return 'N/A';
  try {
    return formatDistance(new Date(timestamp), new Date(), { addSuffix: true });
  } catch {
    return 'Invalid Date';
  }
};

export const formatRelativeTime = (timestamp) => {
  if (!timestamp) return 'N/A';
  try {
    return formatRelative(new Date(timestamp), new Date());
  } catch {
    return 'Invalid Date';
  }
};

export const formatDate = (timestamp) => {
  if (!timestamp) return 'N/A';
  try {
    return format(new Date(timestamp), 'yyyy-MM-dd');
  } catch {
    return 'Invalid Date';
  }
};

export const formatTime = (timestamp) => {
  if (!timestamp) return 'N/A';
  try {
    return format(new Date(timestamp), 'HH:mm:ss');
  } catch {
    return 'Invalid Date';
  }
};

// Number formatters
export const formatNumber = (num, decimals = 0) => {
  if (num === undefined || num === null) return 'N/A';
  return num.toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
};

export const formatPercentage = (value, decimals = 1) => {
  if (value === undefined || value === null) return 'N/A';
  return `${(value * 100).toFixed(decimals)}%`;
};

export const formatCurrency = (amount, currency = 'USD') => {
  if (amount === undefined || amount === null) return 'N/A';
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
};

export const formatDistance = (km) => {
  if (km === undefined || km === null) return 'N/A';
  if (km < 1) return `${(km * 1000).toFixed(0)} m`;
  return `${km.toFixed(1)} km`;
};

export const formatDuration = (minutes) => {
  if (minutes === undefined || minutes === null) return 'N/A';
  
  if (minutes < 60) {
    return `${Math.round(minutes)} min`;
  }
  
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  
  if (hours < 24) {
    return `${hours}h ${Math.round(remainingMinutes)}m`;
  }
  
  const days = Math.floor(hours / 24);
  const remainingHours = hours % 24;
  return `${days}d ${remainingHours}h`;
};

export const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes';
  if (!bytes) return 'N/A';
  
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

// Location formatters
export const formatCoordinates = (lat, lng) => {
  if (lat === undefined || lng === undefined) return 'N/A';
  return `${lat.toFixed(4)}°, ${lng.toFixed(4)}°`;
};

export const formatLatitude = (lat) => {
  if (lat === undefined) return 'N/A';
  const direction = lat >= 0 ? 'N' : 'S';
  return `${Math.abs(lat).toFixed(4)}° ${direction}`;
};

export const formatLongitude = (lng) => {
  if (lng === undefined) return 'N/A';
  const direction = lng >= 0 ? 'E' : 'W';
  return `${Math.abs(lng).toFixed(4)}° ${direction}`;
};

// Disaster severity formatters
export const formatSeverity = (severity) => {
  if (severity === undefined || severity === null) return 'UNKNOWN';
  
  if (severity >= 0.8) return 'CRITICAL';
  if (severity >= 0.6) return 'HIGH';
  if (severity >= 0.4) return 'MEDIUM';
  if (severity >= 0.2) return 'LOW';
  return 'MINOR';
};

export const getSeverityColor = (severity) => {
  if (severity >= 0.8) return '#ff0000';
  if (severity >= 0.6) return '#ff4d4d';
  if (severity >= 0.4) return '#ffb86b';
  if (severity >= 0.2) return '#00ff9d';
  return '#00f3ff';
};

export const getSeverityIcon = (severity) => {
  if (severity >= 0.8) return 'Error';
  if (severity >= 0.6) return 'Warning';
  if (severity >= 0.4) return 'Info';
  if (severity >= 0.2) return 'CheckCircle';
  return 'Info';
};

// Resource formatters
export const formatResourceType = (resource) => {
  const resourceNames = {
    medical_teams: 'Medical Teams',
    shelters: 'Shelters',
    food_packs: 'Food Packs',
    water_liters: 'Water (L)',
    blankets: 'Blankets',
    first_aid_kits: 'First Aid Kits',
    search_rescue: 'Search & Rescue',
    boats: 'Boats',
    pumps: 'Pumps',
    generators: 'Generators',
    fire_equipment: 'Fire Equipment',
    excavators: 'Excavators',
    helicopters: 'Helicopters',
    communication_equipment: 'Communication Equipment',
  };
  
  return resourceNames[resource] || resource.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
};

// Risk level formatters
export const formatRiskLevel = (probability) => {
  if (probability >= 0.8) return 'Extreme';
  if (probability >= 0.6) return 'High';
  if (probability >= 0.4) return 'Moderate';
  if (probability >= 0.2) return 'Low';
  return 'Minimal';
};

// Confidence interval formatters
export const formatConfidenceInterval = (lower, upper, value) => {
  if (!lower || !upper) return 'N/A';
  return `${(lower * 100).toFixed(1)}-${(upper * 100).toFixed(1)}% (${(value * 100).toFixed(1)}%)`;
};

// Array utilities
export const groupBy = (array, key) => {
  return array.reduce((result, item) => {
    const groupKey = item[key];
    if (!result[groupKey]) {
      result[groupKey] = [];
    }
    result[groupKey].push(item);
    return result;
  }, {});
};

export const sumBy = (array, key) => {
  return array.reduce((sum, item) => sum + (item[key] || 0), 0);
};

export const averageBy = (array, key) => {
  if (array.length === 0) return 0;
  return sumBy(array, key) / array.length;
};

// Color utilities
export const hexToRgba = (hex, alpha = 1) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// Validation
export const isValidCoordinates = (lat, lng) => {
  return (
    lat !== undefined &&
    lng !== undefined &&
    !isNaN(lat) &&
    !isNaN(lng) &&
    lat >= -90 &&
    lat <= 90 &&
    lng >= -180 &&
    lng <= 180
  );
};

// Truncate text
export const truncate = (text, length = 50) => {
  if (!text) return '';
  if (text.length <= length) return text;
  return text.substring(0, length) + '...';
};