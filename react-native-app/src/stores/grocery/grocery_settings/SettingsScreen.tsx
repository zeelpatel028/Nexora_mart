import React from 'react';
import AppSettingsView from '../../../components/settings/AppSettingsView';
import storePrefixApi from '../grocery_components/services/storePrefixApi';
import settingsApi from '../grocery_components/services/settingsApi';

export const SettingsScreen: React.FC = () => (
  <AppSettingsView storePrefixApi={storePrefixApi} settingsApi={settingsApi} />
);

export default SettingsScreen;
