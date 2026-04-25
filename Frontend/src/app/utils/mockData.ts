export type TransactionStatus = 'normal' | 'suspicious' | 'flagged';
export type Channel = 'ATM' | 'Online' | 'Mobile' | 'POS' | 'Branch';

export interface Transaction {
  id: string;
  accountId: string;
  timestamp: Date;
  channel: Channel;
  amount: number;
  status: TransactionStatus;
  confidence: number;
  deviceId: string;
  geoTag: string;
  flagReason?: string;
  flagIcon?: string;
}

const flagReasons = [
  { reason: 'Duplicate transaction within 60s', icon: '⏱️' },
  { reason: 'Amount 5x above average', icon: '💸' },
  { reason: 'Off-hours high-value transfer', icon: '🌙' },
  { reason: 'Rapid ATM withdrawals', icon: '📍' },
  { reason: 'First-time international transaction', icon: '🌍' },
  { reason: 'Unusual merchant category', icon: '🏪' },
  { reason: 'Multiple failed PIN attempts', icon: '🔐' },
  { reason: 'Cross-border velocity alert', icon: '✈️' },
];

const channels: Channel[] = ['ATM', 'Online', 'Mobile', 'POS', 'Branch'];
const cities = ['Karachi', 'Lahore', 'Islamabad', 'Rawalpindi', 'Faisalabad', 'Multan', 'Peshawar', 'Quetta'];

function generateAccountId(): string {
  return `PKR${Math.floor(100000 + Math.random() * 900000)}`;
}

function generateDeviceId(): string {
  return `DEV-${Math.random().toString(36).substring(2, 10).toUpperCase()}`;
}

function generateAmount(): number {
  const baseAmounts = [500, 1000, 2000, 5000, 10000, 25000, 50000, 100000, 250000];
  return baseAmounts[Math.floor(Math.random() * baseAmounts.length)];
}

export function generateMockTransactions(count: number): Transaction[] {
  const transactions: Transaction[] = [];
  const now = new Date();

  for (let i = 0; i < count; i++) {
    const timestamp = new Date(now.getTime() - Math.random() * 24 * 60 * 60 * 1000);
    const channel = channels[Math.floor(Math.random() * channels.length)];
    const amount = generateAmount();

    // 15% flagged, 25% suspicious, 60% normal
    const rand = Math.random();
    let status: TransactionStatus;
    let confidence: number;
    let flagReason: string | undefined;
    let flagIcon: string | undefined;

    if (rand < 0.15) {
      status = 'flagged';
      confidence = 85 + Math.random() * 15;
      const flag = flagReasons[Math.floor(Math.random() * flagReasons.length)];
      flagReason = flag.reason;
      flagIcon = flag.icon;
    } else if (rand < 0.4) {
      status = 'suspicious';
      confidence = 60 + Math.random() * 25;
      const flag = flagReasons[Math.floor(Math.random() * flagReasons.length)];
      flagReason = flag.reason;
      flagIcon = flag.icon;
    } else {
      status = 'normal';
      confidence = 95 + Math.random() * 5;
    }

    transactions.push({
      id: `TXN-${timestamp.getTime()}-${i}`,
      accountId: generateAccountId(),
      timestamp,
      channel,
      amount,
      status,
      confidence,
      deviceId: generateDeviceId(),
      geoTag: cities[Math.floor(Math.random() * cities.length)],
      flagReason,
      flagIcon,
    });
  }

  return transactions.sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());
}
