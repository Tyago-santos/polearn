export type Exercise = {
  id: string;
  lessonId?: string | null;
  type: string;
  question: string;
  options?: string[];
  pairs?: { left: string; right?: string }[];
  wordBank?: string[];
  context?: string;
  difficulty?: string;
  topic?: string;
};

export type LevelInfo = {
  level: number;
  title?: string;
  totalXP?: number;
  xpInLevel?: number;
  xpForNextLevel?: number;
  progressPercent?: number;
};

export type Me = {
  id: string;
  name: string;
  email?: string | null;
  picture?: string | null;
  totalXP: number;
  currentStreak: number;
  longestStreak?: number;
  dailyGoalXP: number;
  activeLanguageId?: string | null;
  currentLevel?: string | null;
  onboardingCompleted: boolean;
  level: LevelInfo;
  today?: { xp: number; goalXP: number; completed: boolean; date?: string; percent?: number };
  stats?: Record<string, number>;
  ai?: { provider?: string; demoMode?: boolean; remainingToday?: number; dailyLimit?: number };
  config?: {
    xp?: Record<string, number>;
    levels?: string[];
    dailyGoals?: number[];
  };
  languages?: Array<{
    languageId: string;
    languageName?: string;
    name?: string;
    flag?: string;
    currentLevel: string;
    targetLevel?: string | null;
    xp?: number;
  }>;
  activeLanguage?: { id: string; name: string; flag?: string } | null;
};

export type XpBreakdown = {
  baseXP: number;
  xpEarned: number;
  totalXP: number;
  dailyGoalCompleted?: boolean;
  streak?: number;
  level?: number;
  leveledUp?: boolean;
  challengesCompleted?: string[];
  newAchievements?: Array<{ id: string; title?: string; name?: string; icon?: string; xpReward?: number }>;
};

export type MasteryChange = {
  topic: string;
  before: number;
  after: number;
  delta: number;
  isCorrect?: boolean;
};

export type Correction = {
  exerciseId?: string;
  questionId?: string;
  question?: string;
  isCorrect: boolean;
  userAnswer?: unknown;
  correctAnswer?: unknown;
  explanation?: string | null;
};

export type ApiErrorShape = { message?: string };
