export const accountChangedKey = "sign-letter:account-changed";
const key = (owner) => `sign-letter:practice:v1:${owner}`;

function chooseLetter(letters, previous) {
  const available = [...letters].filter((letter) => letter !== previous);
  return available[Math.floor(Math.random() * available.length)];
}

export function newProgress(letters) {
  return { letter: chooseLetter(letters), solved: false, round: 1, stats: {}, review: [] };
}

function normalize(value, letters, fresh) {
  if (!value || ![...letters].includes(value.letter)) return fresh;
  const stats = {};
  for (const letter of letters) {
    const entry = value.stats?.[letter];
    if (Number.isSafeInteger(entry?.attempts) && entry.attempts > 0 &&
        Number.isSafeInteger(entry.correct) && entry.correct >= 0 && entry.correct <= entry.attempts) {
      stats[letter] = {
        attempts: entry.attempts,
        correct: entry.correct,
        needsReview: entry.needsReview === true && entry.correct < entry.attempts,
      };
    }
  }
  const review = Array.isArray(value.review) && value.review[0] === value.letter
    ? [...new Set(value.review.filter((item) => [...letters].includes(item)))]
    : [];
  return {
    letter: value.letter,
    round: Number.isSafeInteger(value.round) && value.round > 0 ? value.round : 1,
    solved: value.solved === true && Boolean(stats[value.letter]?.correct),
    stats,
    review,
  };
}

export function readProgress(owner, letters, fallback) {
  try {
    const saved = JSON.parse(window.localStorage.getItem(key(owner)));
    return normalize(saved, letters, fallback ?? newProgress(letters));
  } catch {
    return fallback ?? newProgress(letters);
  }
}

export function writeProgress(owner, progress) {
  try {
    window.localStorage.setItem(key(owner), JSON.stringify(progress));
  } catch {
    // The in-memory session still works when browser storage is disabled.
  }
}

export function lockProgress(owner, update) {
  const locks = window.navigator?.locks;
  return locks ? locks.request(key(owner), update) : Promise.resolve(update());
}

export function transferGuestProgress(owner, letters) {
  return lockProgress("guest", () => {
    const guest = readProgress("guest", letters);
    if (guest.round === 1 && !Object.keys(guest.stats).length) return;
    try {
      window.localStorage.setItem(key(owner), JSON.stringify(guest));
      window.localStorage.removeItem(key("guest"));
    } catch {
      // Leave guest progress available when the transfer cannot be stored.
    }
  });
}

export function isProgressChange(event, owner) {
  return event.key === key(owner);
}

export function startRound(current, letters, requested, review = []) {
  return {
    ...current,
    letter: requested ?? chooseLetter(letters, current.letter),
    solved: false,
    round: current.round + 1,
    review,
  };
}

export function recordAttempt(current, expectedRound, actualLetter) {
  if (current.round !== expectedRound || current.solved) return current;
  const previous = current.stats[current.letter] ?? { attempts: 0, correct: 0 };
  const correct = current.letter === actualLetter;
  return {
    ...current,
    solved: correct,
    stats: {
      ...current.stats,
      [current.letter]: {
        attempts: previous.attempts + 1,
        correct: previous.correct + Number(correct),
        needsReview: !correct,
      },
    },
  };
}

export function practiceSummary(progress, letters) {
  const completed = [...letters].filter((letter) => progress.stats[letter]?.correct > 0);
  const points = completed.reduce((total, letter) => total + progress.stats[letter].correct, 0);
  return { completed, points };
}

export function difficultLetters(progress, letters) {
  return [...letters].filter((letter) => progress.stats[letter]?.needsReview)
    .sort((a, b) => {
      const first = progress.stats[a];
      const second = progress.stats[b];
      return (second.attempts - second.correct) - (first.attempts - first.correct);
    });
}
