import type { Publication } from "./publication.ts";

type Faq = Publication & {
  question: string;
  answer: string;
  evidence: string;
};

export const faq: readonly Faq[] = [
  { slug: "demo", published: true, question: "Do I need funds or a wallet?",
    answer: "No. DEMO units are fictional and the prototype does not connect to a wallet.",
    evidence: "simulation-scope" },
  { slug: "fees", published: true, question: "Are there fees?",
    answer: "The simulation is designed with zero simulated fees. No real funds move.",
    evidence: "simulation-scope" },
  { slug: "reset", published: true, question: "What happens on reload?",
    answer: "Once the simulation is available, reloading will restart its original scenario.",
    evidence: "simulation-scope" },
  { slug: "limitations", published: true, question: "Can I use DEMO units outside this site?",
    answer: "No. DEMO units represent neither currency nor actual staked assets.",
    evidence: "simulation-scope" },
];
