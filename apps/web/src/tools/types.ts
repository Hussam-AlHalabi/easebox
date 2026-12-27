import type { ComponentType, LazyExoticComponent } from 'react';

export type CategoryId = 'media' | 'security' | 'sharing' | 'text';

export interface Category {
  id: CategoryId;
  name: string;
}

export interface ToolDefinition {
  /** Used in the address: /tools/<slug>. Never change it once published. */
  slug: string;
  name: string;
  /** One sentence that says what the tool does, in plain words. */
  summary: string;
  categoryId: CategoryId;
  /** Extra words people might search for. */
  keywords: readonly string[];
  /** True when the tool does all its work in the browser and sends nothing out. */
  runsOnDevice: boolean;
  /** Loaded on demand so the home page stays small. */
  component: LazyExoticComponent<ComponentType>;
}
