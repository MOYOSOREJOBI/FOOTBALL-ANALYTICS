import { useState, useCallback } from 'react';

export interface PlayerFilters {
  q: string;
  position: string;
  team: string;
  price_min: string;
  price_max: string;
  sort: string;
  page: number;
  page_size: number;
}

const defaultFilters: PlayerFilters = {
  q: '',
  position: '',
  team: '',
  price_min: '',
  price_max: '',
  sort: 'total_points',
  page: 1,
  page_size: 25,
};

export function usePlayerFilters() {
  const [filters, setFilters] = useState<PlayerFilters>(defaultFilters);

  const updateFilter = useCallback((key: keyof PlayerFilters, value: string | number) => {
    setFilters(prev => ({
      ...prev,
      [key]: value,
      ...(key !== 'page' ? { page: 1 } : {}),
    }));
  }, []);

  const resetFilters = useCallback(() => {
    setFilters(defaultFilters);
  }, []);

  const filtersAsParams = useCallback(() => {
    const params: Record<string, string | number> = {};
    if (filters.q) params.q = filters.q;
    if (filters.position) params.position = filters.position;
    if (filters.team) params.team = filters.team;
    if (filters.price_min) params.price_min = filters.price_min;
    if (filters.price_max) params.price_max = filters.price_max;
    params.sort = filters.sort;
    params.page = filters.page;
    params.page_size = filters.page_size;
    return params;
  }, [filters]);

  return { filters, updateFilter, resetFilters, filtersAsParams };
}
