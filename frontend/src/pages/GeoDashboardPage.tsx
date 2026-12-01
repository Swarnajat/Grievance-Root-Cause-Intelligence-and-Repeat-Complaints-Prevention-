import React, { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import L from 'leaflet';
import { Layers, MapPin, ShieldAlert } from 'lucide-react';
import { apiClient } from '../lib/api';
import { useFilters } from '../context/FilterContext';
import type { DistrictGeoFeature } from '../types';
import {
  Card,
  ErrorState,
  LoadingSkeleton,
  ProvenanceBadge,
  SectionHeader,
} from '../components/ui/Primitives';

export const GeoDashboardPage: React.FC = () => {
  const { departmentId, districtId } = useFilters();
  const [categoryFilter, setCategoryFilter] = useState('');
  const [layerMode, setLayerMode] = useState<'clusters' | 'heatmap'>('clusters');
  const [selectedDistrict, setSelectedDistrict] = useState<DistrictGeoFeature | null>(null);

  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  const { data: refData } = useQuery({
    queryKey: ['reference-data'],
    queryFn: () => apiClient.referenceData(),
  });

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['geo-hotspots', departmentId, districtId, categoryFilter],
    queryFn: () =>
      apiClient.geographicHotspots({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
        category_id: categoryFilter || undefined,
      }),
  });

  useEffect(() => {
    if (data?.districts.length && !selectedDistrict) {
      setSelectedDistrict(data.districts[0]);
    }
  }, [data, selectedDistrict]);

  useEffect(() => {
    if (!mapContainerRef.current) return;
    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: [23.4, 78.2],
        zoom: 6,
        scrollWheelZoom: false,
      });
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors | Illustrative District Overlay',
        maxZoom: 12,
      }).addTo(map);
      mapInstanceRef.current = map;
      layerGroupRef.current = L.layerGroup().addTo(map);
    }
  }, []);

  useEffect(() => {
    const group = layerGroupRef.current;
    if (!group || !data) return;
    group.clearLayers();

    data.districts.forEach((d) => {
      const intensityColor =
        d.repeat_grievances >= 100
          ? '#B45309'
          : d.repeat_grievances >= 30
          ? '#D97706'
          : '#0F766E';

      if (d.boundary_polygon && d.boundary_polygon.length >= 3) {
        const poly = L.polygon(d.boundary_polygon as L.LatLngExpression[], {
          color: intensityColor,
          weight: 1.5,
          fillColor: intensityColor,
          fillOpacity: layerMode === 'heatmap' ? 0.35 : 0.14,
        });
        poly.on('click', () => setSelectedDistrict(d));
        poly.addTo(group);
      }

      const radius = Math.max(8, Math.min(28, Math.sqrt(Math.max(d.total_grievances, 1)) * 1.4));
      const marker = L.circleMarker([d.centroid_lat, d.centroid_lng], {
        radius,
        color: '#0F2942',
        weight: 1.5,
        fillColor: intensityColor,
        fillOpacity: layerMode === 'heatmap' ? 0.65 : 0.85,
      });
      marker.bindTooltip(
        `${d.name_en}: ${d.total_grievances} grievances (${d.repeat_grievances} repeats)`
      );
      marker.on('click', () => setSelectedDistrict(d));
      marker.addTo(group);
    });
  }, [data, layerMode]);

  useEffect(() => {
    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (error || !data) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : 'Failed to load geographic hotspots'}
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Geographic Intelligence Dashboard (Madhya Pradesh)"
        subtitle="District-level and block-aggregated grievance concentration. Individual complainant locations are never displayed."
        actions={<ProvenanceBadge kind="demo" label="ILLUSTRATIVE MAP • DEMO DATA" />}
      />

      <Card className="border-amber-200 bg-amber-50/70">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-2 text-xs text-amber-950">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-saffron-700" aria-hidden="true" />
            <span>{data.map_precision_disclaimer}</span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter map by category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="">All Service Categories</option>
              {(refData?.categories || []).map((c) => (
                <option key={c.id} value={c.id}>
                  {c.category_name}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() =>
                setLayerMode((m) => (m === 'clusters' ? 'heatmap' : 'clusters'))
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-navy-900"
            >
              <Layers className="h-3.5 w-3.5 text-tealaccent-700" aria-hidden="true" />
              <span>View: {layerMode === 'clusters' ? 'Cluster Markers' : 'Intensity Overlay'}</span>
            </button>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="overflow-hidden p-0 lg:col-span-2">
          <div
            ref={mapContainerRef}
            aria-label="Interactive Madhya Pradesh district grievance concentration map"
            className="h-[440px] w-full"
          />
        </Card>

        {/* District Drill-Down Panel */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <div className="flex items-center gap-2">
              <MapPin className="h-4 w-4 text-saffron-700" aria-hidden="true" />
              <h2 className="text-base font-bold text-navy-900">
                {selectedDistrict ? selectedDistrict.name_en : 'Select a District'}
              </h2>
            </div>
            {selectedDistrict && (
              <span className="text-xs font-medium text-slate-500">
                {selectedDistrict.division} Division
              </span>
            )}
          </div>

          {selectedDistrict && (
            <div className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-2.5">
                <div className="rounded-lg bg-slate-50 p-2.5">
                  <p className="text-slate-500">Total Analysed</p>
                  <p className="text-lg font-bold text-navy-900">
                    {selectedDistrict.total_grievances}
                  </p>
                </div>
                <div className="rounded-lg bg-amber-50 p-2.5">
                  <p className="text-saffron-700">Repeat Rate</p>
                  <p className="text-lg font-bold text-saffron-700">
                    {selectedDistrict.repeat_rate_pct}% ({selectedDistrict.repeat_grievances})
                  </p>
                </div>
                <div className="rounded-lg bg-slate-50 p-2.5">
                  <p className="text-slate-500">Active Clusters</p>
                  <p className="text-lg font-bold text-tealaccent-700">
                    {selectedDistrict.active_clusters}
                  </p>
                </div>
                <div className="rounded-lg bg-govgreen-50 p-2.5">
                  <p className="text-govgreen-700">Active Interventions</p>
                  <p className="text-lg font-bold text-govgreen-700">
                    {selectedDistrict.verified_interventions}
                  </p>
                </div>
              </div>

              <div>
                <h3 className="mb-1.5 font-bold uppercase text-navy-900">
                  Major Grievance Categories
                </h3>
                <ul className="space-y-1">
                  {selectedDistrict.top_categories.map((c) => (
                    <li key={c.category} className="flex justify-between rounded bg-slate-50 px-2.5 py-1.5">
                      <span>{c.category}</span>
                      <strong>{c.count}</strong>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="mb-1.5 font-bold uppercase text-navy-900">
                  Block-Level Aggregated Hotspots
                </h3>
                <ul className="space-y-1">
                  {selectedDistrict.block_hotspots.map((b) => (
                    <li key={b.block} className="flex justify-between rounded bg-slate-50 px-2.5 py-1.5">
                      <span>{b.block}</span>
                      <span>
                        <strong>{b.total}</strong> ({b.repeat} repeat)
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {/* Accessible District Quick-Select List for keyboard users */}
          <div className="border-t border-slate-200 pt-3">
            <label htmlFor="geo-district-select" className="mb-1 block text-xs font-semibold text-slate-600">
              Keyboard District Drill-Down
            </label>
            <select
              id="geo-district-select"
              value={selectedDistrict?.district_id || ''}
              onChange={(e) => {
                const found = data.districts.find((d) => d.district_id === e.target.value);
                if (found) setSelectedDistrict(found);
              }}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              {data.districts.map((d) => (
                <option key={d.district_id} value={d.district_id}>
                  {d.name_en} ({d.total_grievances} records)
                </option>
              ))}
            </select>
          </div>
        </Card>
      </div>
    </div>
  );
};
