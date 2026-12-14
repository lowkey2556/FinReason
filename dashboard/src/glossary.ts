// Single source of truth for every term the dashboard explains. One plain sentence, plus a small ₹ example where it helps.

export interface GlossaryEntry {
  term: string;
  /** Spelled-out name, used on first mention. */
  long?: string;
  kind: "finance" | "ml";
  plain: string;
  example?: string;
}

export const GLOSSARY: Record<string, GlossaryEntry> = {
  gst: {
    term: "GST",
    long: "Goods and Services Tax",
    kind: "finance",
    plain: "India's tax on most sales of goods and services, added on top of the price.",
    example: "A ₹1,000 shirt at 12% GST costs ₹1,120.",
  },
  cgst_sgst_igst: {
    term: "CGST / SGST / IGST",
    long: "Central, State and Integrated GST",
    kind: "finance",
    plain:
      "Within one state, GST is split half to the centre (CGST) and half to the state (SGST); between states it is charged as one IGST.",
    example: "18% on ₹10,000 inside Karnataka is ₹900 CGST + ₹900 SGST; sold to Kerala it is ₹1,800 IGST.",
  },
  itc: {
    term: "ITC",
    long: "Input tax credit",
    kind: "finance",
    plain:
      "GST a business already paid on its purchases, which it can subtract from the GST it owes on its sales.",
    example: "Collect ₹5,000 GST, paid ₹3,000 on inputs: pay only ₹2,000.",
  },
  reverse_charge: {
    term: "Reverse charge",
    kind: "finance",
    plain: "For some purchases the buyer, not the seller, pays the GST to the government.",
    example: "A company hiring a goods transport agency pays the 5% GST itself.",
  },
  tds: {
    term: "TDS",
    long: "Tax deducted at source",
    kind: "finance",
    plain: "Tax the payer holds back from a payment and sends to the government on the receiver's behalf.",
    example: "Paying ₹1,00,000 in professional fees at 10% TDS: send ₹90,000, deposit ₹10,000.",
  },
  regimes: {
    term: "Old vs new regime",
    kind: "finance",
    plain:
      "Two ways to compute income tax: the old one allows many deductions, the new one has lower rates but few deductions.",
    example: "Someone with large 80C and HRA claims may pay less under the old regime.",
  },
  slm: {
    term: "SLM",
    long: "Straight-line method",
    kind: "finance",
    plain: "Depreciation that takes the same amount off an asset's value every year.",
    example: "A ₹5,00,000 machine over 10 years loses ₹50,000 a year.",
  },
  wdv: {
    term: "WDV",
    long: "Written-down value",
    kind: "finance",
    plain:
      "Depreciation that takes a fixed percentage of the remaining value each year, so the amount shrinks over time.",
    example: "15% of ₹1,00,000 is ₹15,000 in year one, then 15% of ₹85,000 in year two.",
  },
  ind_as: {
    term: "Ind AS",
    long: "Indian Accounting Standards",
    kind: "finance",
    plain:
      "India's rules for how companies record things like leases, revenue and inventory in their accounts.",
  },
  gstr: {
    term: "GSTR reconciliation",
    kind: "finance",
    plain:
      "Checking a business's GST returns against its own books and its suppliers' filings to find mismatches.",
    example: "Books claim ₹40,000 credit but suppliers only filed ₹36,000: ₹4,000 is at risk.",
  },
  emi: {
    term: "EMI",
    long: "Equated monthly instalment",
    kind: "finance",
    plain: "The fixed monthly payment that pays off a loan and its interest over the loan's term.",
    example: "₹10,00,000 at 9% for 20 years is about ₹8,997 a month.",
  },
  sft: {
    term: "SFT",
    long: "Supervised fine-tuning",
    kind: "ml",
    plain:
      "Training a model by showing it questions with correct worked answers, so it learns to imitate them.",
  },
  lora: {
    term: "LoRA",
    long: "Low-rank adaptation",
    kind: "ml",
    plain: "A cheap way to fine-tune: freeze the model and train a small set of add-on weights instead.",
  },
  grpo: {
    term: "GRPO",
    long: "Group relative policy optimization",
    kind: "ml",
    plain:
      "Training by trial and reward: the model tries several answers per question and is pushed toward the ones that score better than the group's average.",
  },
  reward: {
    term: "Reward",
    kind: "ml",
    plain:
      "The score a training answer gets; here, points for the right number and for the required 'ANSWER:' format.",
  },
  quantization: {
    term: "Quantization",
    kind: "ml",
    plain:
      "Storing a model's numbers with fewer bits (for example 4 instead of 16) so it uses less memory and costs less to run.",
  },
  ci: {
    term: "Confidence interval",
    kind: "ml",
    plain:
      "A range that likely contains the true accuracy; we resample the questions 1,000 times and keep the middle 95% of results.",
  },
  tokens: {
    term: "Tokens",
    kind: "ml",
    plain:
      "The word pieces a model reads and writes; more output tokens means more time and cost per answer.",
  },
  latency: {
    term: "Latency",
    kind: "ml",
    plain: "How long one answer takes, from sending the question to the last word.",
  },
};

export type GlossaryKey = keyof typeof GLOSSARY;
