import React from 'react';

interface HealthDataHintProps {
  /** Hinweis für Upload-Felder (erwähnt zusätzlich Atteste) */
  upload?: boolean;
}

/**
 * Datenschutz-Hinweis an Freitext- und Upload-Feldern:
 * Gesundheitsdaten (Art. 9 DSGVO) gehören nicht in VertretungsFlow.
 */
const HealthDataHint: React.FC<HealthDataHintProps> = ({ upload = false }) => (
  <p className="text-xs text-gray-500 mt-1">
    {upload
      ? 'Bitte keine Atteste oder anderen Unterlagen mit Gesundheitsangaben hochladen.'
      : 'Bitte keine Gesundheitsangaben eintragen.'}
  </p>
);

export default HealthDataHint;
