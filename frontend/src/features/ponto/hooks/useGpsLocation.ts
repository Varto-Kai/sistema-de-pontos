import { useState, useEffect, useCallback } from 'react';
import { GpsLocationData, GpsSimulationMode } from '../types';
import {
  SIMULATED_LOCATIONS,
  calculateHaversineDistance,
  isWithinPerimeter,
} from '../utils/haversine';

export function useGpsLocation(initialMode: GpsSimulationMode = 'sede') {
  const [mode, setModeState] = useState<GpsSimulationMode>(initialMode);
  const [locationData, setLocationData] = useState<GpsLocationData>(() => {
    const defaultLoc = SIMULATED_LOCATIONS.sede;
    const dist = calculateHaversineDistance(defaultLoc.lat, defaultLoc.lng);
    return {
      lat: defaultLoc.lat,
      lng: defaultLoc.lng,
      accuracy: defaultLoc.accuracy,
      distanceToSede: dist,
      isInsidePerimeter: isWithinPerimeter(dist),
      mode: 'sede',
      loading: false,
      error: null,
    };
  });

  const updateCoordinates = useCallback(
    (lat: number | null, lng: number | null, accuracy: number, targetMode: GpsSimulationMode) => {
      const dist = calculateHaversineDistance(lat, lng);
      setLocationData({
        lat,
        lng,
        accuracy,
        distanceToSede: dist,
        isInsidePerimeter: isWithinPerimeter(dist),
        mode: targetMode,
        loading: false,
        error: null,
      });
    },
    []
  );

  const setMode = useCallback(
    (newMode: GpsSimulationMode) => {
      setModeState(newMode);

      if (newMode === 'sede') {
        const sede = SIMULATED_LOCATIONS.sede;
        updateCoordinates(sede.lat, sede.lng, sede.accuracy, 'sede');
      } else if (newMode === 'externo') {
        const ext = SIMULATED_LOCATIONS.externo;
        updateCoordinates(ext.lat, ext.lng, ext.accuracy, 'externo');
      } else if (newMode === 'real') {
        if (!navigator.geolocation) {
          setLocationData((prev) => ({
            ...prev,
            mode: 'real',
            loading: false,
            error: 'Geolocalização não suportada pelo navegador.',
          }));
          return;
        }

        setLocationData((prev) => ({ ...prev, mode: 'real', loading: true, error: null }));

        navigator.geolocation.getCurrentPosition(
          (pos) => {
            updateCoordinates(
              pos.coords.latitude,
              pos.coords.longitude,
              pos.coords.accuracy,
              'real'
            );
          },
          (err) => {
            console.warn('Erro ao obter GPS real, caindo para simulação Sede:', err.message);
            const sede = SIMULATED_LOCATIONS.sede;
            const dist = calculateHaversineDistance(sede.lat, sede.lng);
            setLocationData({
              lat: sede.lat,
              lng: sede.lng,
              accuracy: sede.accuracy,
              distanceToSede: dist,
              isInsidePerimeter: isWithinPerimeter(dist),
              mode: 'real',
              loading: false,
              error: `Permissão de localização indisponível (${err.message}). Exibindo sede padrão.`,
            });
          },
          { enableHighAccuracy: true, timeout: 10000, maximumAge: 30000 }
        );
      }
    },
    [updateCoordinates]
  );

  useEffect(() => {
    if (mode === 'real') {
      setMode('real');
    }
  }, [mode, setMode]);

  return {
    location: locationData,
    setMode,
  };
}
