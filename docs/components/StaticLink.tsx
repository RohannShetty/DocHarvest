import type { AnchorHTMLAttributes } from 'react';

type StaticLinkProps = Omit<AnchorHTMLAttributes<HTMLAnchorElement>, 'href'> & {
  href: `/${string}`;
};

/** Link to exported HTML directly; no Next RSC prefetch or client route fetch. */
export function StaticLink({ href, ...props }: StaticLinkProps) {
  return <a {...props} href={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ''}${href}`} />;
}
