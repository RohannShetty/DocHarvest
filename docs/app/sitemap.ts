import type { MetadataRoute } from "next";

import { SITE_ORIGIN, PRIVATE_PREVIEW } from "../lib/site";
import { STATS } from "../lib/stats";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  if (PRIVATE_PREVIEW) return [];
  const lastModified = new Date(STATS.statsUpdated);

  return [
    {
      url: SITE_ORIGIN,
      lastModified,
      changeFrequency: "weekly",
      priority: 1,
    },
    {
      url: `${SITE_ORIGIN}compatibility/`,
      lastModified,
      changeFrequency: "weekly",
      priority: 0.9,
    },
    {
      url: `${SITE_ORIGIN}mcp/`,
      lastModified,
      changeFrequency: "weekly",
      priority: 0.9,
    },
    {
      url: `${SITE_ORIGIN}platforms/`,
      lastModified,
      changeFrequency: "weekly",
      priority: 0.9,
    },
    {
      url: `${SITE_ORIGIN}outputs/`,
      lastModified,
      changeFrequency: "weekly",
      priority: 0.9,
    },
    {
      url: `${SITE_ORIGIN}compare/`,
      lastModified,
      changeFrequency: "weekly",
      priority: 0.8,
    },
  ];
}
