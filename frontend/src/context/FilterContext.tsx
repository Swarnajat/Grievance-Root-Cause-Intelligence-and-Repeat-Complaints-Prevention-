import React, { createContext, useContext, useMemo, useState } from 'react';
import { TRANSLATIONS, type Locale } from '../i18n/translations';

export type PageKey =
  | 'dashboard'
  | 'explorer'
  | 'root-cause'
  | 'repeat'
  | 'geo'
  | 'interventions'
  | 'impact'
  | 'workspace'
  | 'governance';

interface FilterContextValue {
  activePage: PageKey;
  setActivePage: (page: PageKey) => void;
  departmentId: string;
  setDepartmentId: (id: string) => void;
  districtId: string;
  setDistrictId: (id: string) => void;
  dateRangeDays: string;
  setDateRangeDays: (days: string) => void;
  globalSearch: string;
  setGlobalSearch: (q: string) => void;
  locale: Locale;
  setLocale: (loc: Locale) => void;
  t: (key: string) => string;
  dateParams: { date_from?: string; date_to?: string };
}

const FilterContext = createContext<FilterContextValue | null>(null);

export const FilterProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activePage, setActivePage] = useState<PageKey>('dashboard');
  const [departmentId, setDepartmentId] = useState<string>('');
  const [districtId, setDistrictId] = useState<string>('');
  const [dateRangeDays, setDateRangeDays] = useState<string>('90');
  const [globalSearch, setGlobalSearch] = useState<string>('');
  const [locale, setLocale] = useState<Locale>('en');

  const dateParams = useMemo(() => {
    if (!dateRangeDays || dateRangeDays === 'all') return {};
    const days = Number(dateRangeDays);
    if (Number.isNaN(days) || days <= 0) return {};
    const to = new Date();
    const from = new Date(to.getTime() - days * 24 * 60 * 60 * 1000);
    return {
      date_from: from.toISOString(),
      date_to: to.toISOString(),
    };
  }, [dateRangeDays]);

  const t = useMemo(
    () => (key: string) => TRANSLATIONS[locale][key] ?? TRANSLATIONS.en[key] ?? key,
    [locale]
  );

  return (
    <FilterContext.Provider
      value={{
        activePage,
        setActivePage,
        departmentId,
        setDepartmentId,
        districtId,
        setDistrictId,
        dateRangeDays,
        setDateRangeDays,
        globalSearch,
        setGlobalSearch,
        locale,
        setLocale,
        t,
        dateParams,
      }}
    >
      {children}
    </FilterContext.Provider>
  );
};

export function useFilters(): FilterContextValue {
  const ctx = useContext(FilterContext);
  if (!ctx) throw new Error('useFilters must be used inside FilterProvider');
  return ctx;
}
