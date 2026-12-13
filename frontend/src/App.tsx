import React from 'react';
import { HashRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ErrorBoundary } from './components/ErrorBoundary';
import { AppLayout } from './layouts/AppLayout';
import { DashboardPage } from './pages/DashboardPage';
import {
  ContentStudioPage, StoryGeneratorPage, CharacterStudioPage, AnimationStudioPage,
  VideoEditorPage, VideoLibraryPage, ApprovalCenterPage, ContentCalendarPage
} from './pages/StudioPages';
import {
  YouTubePage, AnalyticsPage,
  MonetizationPage, AutomationTasksPage, ActivityLogsPage, SettingsPage
} from './pages/PlatformPages';

export const App: React.FC = () => {
  return (
    <ErrorBoundary>
      <HashRouter>
        <Routes>
        <Route path="/" element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="studio" element={<ContentStudioPage />} />
          <Route path="stories" element={<StoryGeneratorPage />} />
          <Route path="characters" element={<CharacterStudioPage />} />
          <Route path="animation" element={<AnimationStudioPage />} />
          <Route path="editor" element={<VideoEditorPage />} />
          <Route path="library" element={<VideoLibraryPage />} />
          <Route path="approval" element={<ApprovalCenterPage />} />
          <Route path="calendar" element={<ContentCalendarPage />} />
          <Route path="youtube" element={<YouTubePage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="monetization" element={<MonetizationPage />} />
          <Route path="automation" element={<AutomationTasksPage />} />
          <Route path="logs" element={<ActivityLogsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </HashRouter>
    </ErrorBoundary>
  );
};

export default App;
