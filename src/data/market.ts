import history from './sda-history.json';

export const current = history[history.length - 1];
export const au = current.states.AU;
export const format = (n: number | null) => n == null ? 'Unavailable' : n.toLocaleString('en-AU');
export const share = (n: number, total: number) => total ? Math.round(100 * n / total) + '%' : 'Unavailable';
