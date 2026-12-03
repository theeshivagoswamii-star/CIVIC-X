"use client";

import React, { useEffect, useRef } from "react";

export interface MapMarker {
  id: string;
  label: string;
  sublabel?: string;
  latitude: number;
  longitude: number;
  priority?: string;
  status?: string;
}

interface CivicMapProps {
  markers?: MapMarker[];
  center?: [number, number];
  zoom?: number;
  heightClass?: string;
  pickMode?: boolean;
  pickedCoords?: { lat: number; lng: number } | null;
  onPickCoords?: (lat: number, lng: number) => void;
}

export function CivicMap({
  markers = [],
  center = [26.8467, 80.9462],
  zoom = 12,
  heightClass = "h-80",
  pickMode = false,
  pickedCoords = null,
  onPickCoords,
}: CivicMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<import("leaflet").Map | null>(null);
  const layerGroupRef = useRef<import("leaflet").LayerGroup | null>(null);

  useEffect(() => {
    let active = true;
    let mapInstance: import("leaflet").Map | null = null;

    (async () => {
      if (!containerRef.current || mapRef.current) return;
      const L = await import("leaflet");
      if (!active || !containerRef.current) return;

      mapInstance = L.map(containerRef.current, {
        center,
        zoom,
        scrollWheelZoom: false,
      });

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19,
      }).addTo(mapInstance);

      const group = L.layerGroup().addTo(mapInstance);
      mapRef.current = mapInstance;
      layerGroupRef.current = group;

      if (pickMode && onPickCoords) {
        mapInstance.on("click", (e) => {
          onPickCoords(Number(e.latlng.lat.toFixed(5)), Number(e.latlng.lng.toFixed(5)));
        });
      }
    })();

    return () => {
      active = false;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        layerGroupRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    (async () => {
      const L = await import("leaflet");
      const group = layerGroupRef.current;
      const map = mapRef.current;
      if (!group || !map) return;

      group.clearLayers();

      for (const m of markers) {
        const color =
          m.priority === "critical"
            ? "#DC2626"
            : m.priority === "high"
            ? "#F59E0B"
            : m.status === "RESOLVED"
            ? "#0D9488"
            : "#2563EB";

        const circle = L.circleMarker([m.latitude, m.longitude], {
          radius: 8,
          fillColor: color,
          color: "#ffffff",
          weight: 2,
          opacity: 1,
          fillOpacity: 0.9,
        });
        circle.bindPopup(
          `<div style="font-family:Inter,sans-serif;font-size:12px;">
            <strong>${m.label}</strong><br/>
            <span>${m.sublabel || ""}</span>
          </div>`
        );
        circle.addTo(group);
      }

      if (pickedCoords) {
        L.circleMarker([pickedCoords.lat, pickedCoords.lng], {
          radius: 10,
          fillColor: "#0D9488",
          color: "#10243A",
          weight: 3,
          fillOpacity: 0.95,
        })
          .bindPopup(`Selected Location (${pickedCoords.lat}, ${pickedCoords.lng})`)
          .addTo(group);
        map.setView([pickedCoords.lat, pickedCoords.lng], map.getZoom());
      } else if (markers.length > 0 && !pickMode) {
        const bounds = L.latLngBounds(markers.map((m) => [m.latitude, m.longitude]));
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [30, 30], maxZoom: 13 });
        }
      }
    })();
  }, [markers, pickedCoords, pickMode]);

  return (
    <div
      ref={containerRef}
      className={`w-full ${heightClass} rounded-xl overflow-hidden border border-slate-200 dark:border-slate-700 z-0`}
    />
  );
}

