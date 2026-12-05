import React from 'react';
import AppSettingsView from '../../../../components/settings/AppSettingsView';
import storePrefixApi from '../../services/storePrefixApi';
import settingsApi from '../../services/settingsApi';

export const SettingsScreen: React.FC = () => (
  <AppSettingsView storePrefixApi={storePrefixApi} settingsApi={settingsApi} />
);

export default SettingsScreen;
