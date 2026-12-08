import type { Brief, BriefInput } from "@/lib/api";

export type Option = { value: string; label: string };

export const PRODUCT_CATEGORIES: readonly Option[] = [
  { value: "tops", label: "Tops" },
  { value: "bottoms", label: "Bottoms" },
  { value: "dresses", label: "Dresses" },
  { value: "outerwear", label: "Outerwear" },
  { value: "activewear", label: "Activewear" },
  { value: "ethnic_wear", label: "Ethnic wear" },
  { value: "accessories", label: "Accessories" },
  { value: "footwear", label: "Footwear" },
];

export const GENDERS: readonly Option[] = [
  { value: "women", label: "Women" },
  { value: "men", label: "Men" },
  { value: "unisex", label: "Unisex" },
  { value: "kids", label: "Kids" },
];

export const PRICE_TIERS: readonly Option[] = [
  { value: "budget", label: "Budget" },
  { value: "mid_range", label: "Mid-range" },
  { value: "premium", label: "Premium" },
  { value: "luxury", label: "Luxury" },
];

export const CURRENCIES: readonly Option[] = [
  { value: "INR", label: "INR (₹)" },
  { value: "USD", label: "USD ($)" },
  { value: "EUR", label: "EUR (€)" },
  { value: "GBP", label: "GBP (£)" },
];

export const LAUNCH_TARGETS: readonly Option[] = [
  { value: "within_3_months", label: "Within 3 months" },
  { value: "3_to_6_months", label: "3 to 6 months" },
  { value: "6_to_12_months", label: "6 to 12 months" },
  { value: "over_12_months", label: "More than 12 months" },
];

/** Everything is a string while the person is typing; validateBrief converts it. */
export type BriefFormValues = {
  product_category: string;
  audience_gender: string;
  audience_age_min: string;
  audience_age_max: string;
  audience_region: string;
  price_tier: string;
  budget_amount: string;
  budget_currency: string;
  launch_target: string;
  style_keywords: string;
  notes: string;
};

export type FieldErrors = Partial<Record<keyof BriefFormValues, string>>;

export const emptyValues: BriefFormValues = {
  product_category: "",
  audience_gender: "",
  audience_age_min: "",
  audience_age_max: "",
  audience_region: "",
  price_tier: "",
  budget_amount: "",
  budget_currency: "INR",
  launch_target: "",
  style_keywords: "",
  notes: "",
};

export function valuesFromBrief(brief: Brief): BriefFormValues {
  return {
    product_category: brief.product_category,
    audience_gender: brief.audience_gender,
    audience_age_min: String(brief.audience_age_min),
    audience_age_max: String(brief.audience_age_max),
    audience_region: brief.audience_region,
    price_tier: brief.price_tier,
    budget_amount: brief.budget_amount,
    budget_currency: brief.budget_currency,
    launch_target: brief.launch_target,
    style_keywords: brief.style_keywords.join(", "),
    notes: brief.notes ?? "",
  };
}

/** Comma or newline separated, trimmed, lowercased, no blanks, no duplicates. */
export function parseKeywords(text: string): string[] {
  const seen: string[] = [];
  for (const part of text.split(/[,\n]/)) {
    const keyword = part.trim().toLowerCase();
    if (keyword && !seen.includes(keyword)) seen.push(keyword);
  }
  return seen;
}

function isOneOf(value: string, options: readonly Option[]): boolean {
  return options.some((option) => option.value === value);
}

function parseAge(text: string): number | null {
  const trimmed = text.trim();
  if (!/^\d{1,3}$/.test(trimmed)) return null;
  const age = Number(trimmed);
  return age >= 0 && age <= 100 ? age : null;
}

/**
 * Mirrors the server rules so mistakes show up before a round trip.
 * The server still validates everything; it is the authority.
 */
export function validateBrief(values: BriefFormValues): {
  errors: FieldErrors;
  input: BriefInput | null;
} {
  const errors: FieldErrors = {};

  if (!isOneOf(values.product_category, PRODUCT_CATEGORIES))
    errors.product_category = "Choose a product category.";
  if (!isOneOf(values.audience_gender, GENDERS)) errors.audience_gender = "Choose an audience.";
  if (!isOneOf(values.price_tier, PRICE_TIERS)) errors.price_tier = "Choose a price tier.";
  if (!isOneOf(values.budget_currency, CURRENCIES)) errors.budget_currency = "Choose a currency.";
  if (!isOneOf(values.launch_target, LAUNCH_TARGETS))
    errors.launch_target = "Choose a launch target.";

  const ageMin = parseAge(values.audience_age_min);
  const ageMax = parseAge(values.audience_age_max);
  if (ageMin === null) errors.audience_age_min = "Enter a whole number from 0 to 100.";
  if (ageMax === null) errors.audience_age_max = "Enter a whole number from 0 to 100.";
  if (ageMin !== null && ageMax !== null && ageMin > ageMax)
    errors.audience_age_min = "Minimum age cannot be higher than maximum age.";

  const region = values.audience_region.trim();
  if (!region) errors.audience_region = "Enter where your customers are.";
  else if (region.length > 120) errors.audience_region = "Use 120 characters or fewer.";

  // Allow "1,50,000" style input; send plain digits as a string so no float is involved.
  const budget = values.budget_amount.replace(/[,\s]/g, "");
  if (!/^\d{1,12}(\.\d{1,2})?$/.test(budget) || Number(budget) <= 0)
    errors.budget_amount = "Enter an amount above 0, with at most 2 decimal places.";

  const keywords = parseKeywords(values.style_keywords);
  if (keywords.length > 10) errors.style_keywords = "Use 10 keywords or fewer.";
  else if (keywords.some((k) => k.length > 40))
    errors.style_keywords = "Each keyword must be 40 characters or fewer.";

  const notes = values.notes.trim();
  if (notes.length > 2000) errors.notes = "Use 2000 characters or fewer.";

  if (Object.keys(errors).length > 0 || ageMin === null || ageMax === null) {
    return { errors, input: null };
  }

  return {
    errors,
    input: {
      product_category: values.product_category,
      audience_gender: values.audience_gender,
      audience_age_min: ageMin,
      audience_age_max: ageMax,
      audience_region: region,
      price_tier: values.price_tier,
      budget_amount: budget,
      budget_currency: values.budget_currency,
      launch_target: values.launch_target,
      style_keywords: keywords,
      notes: notes || null,
    },
  };
}
