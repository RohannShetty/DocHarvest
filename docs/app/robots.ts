import type { MetadataRoute } from "next";

import { SITE_ORIGIN, PRIVATE_PREVIEW } from "../lib/site";

export const dynamic = "force-static";


export default function robots(): MetadataRoute.Robots {
  // Allow crawlers to read the noindex metadata in a private preview.
  if (PRIVATE_PREVIEW) return { rules: { userAgent: "*", allow: "/" } };

  return {
    rules: {
      userAgent: "*",
      allow: "/",
    },
    sitemap: `${SITE_ORIGIN}sitemap.xml`,
  };
}
