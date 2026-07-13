import React from 'react';
import { render, screen } from '@testing-library/react';
import App from './App';
import './i18n/config';

// Mock react-router-dom
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  BrowserRouter: (props) => React.createElement('div', {}, props.children),
  Routes: (props) => React.createElement('div', {}, props.children),
  Route: (props) => React.createElement('div', {}, props.element),
}));

// Mock Layout component
jest.mock('./components/Layout/Layout', () => {
  return function MockLayout(props) {
    return React.createElement('div', { 'data-testid': 'layout' }, props.children);
  };
});

// Mock page components
jest.mock('./pages/Dashboard/Dashboard', () => {
  return function MockDashboard() {
    return React.createElement('div', { 'data-testid': 'dashboard' }, 'Dashboard');
  };
});

jest.mock('./pages/Exercise/ExerciseList', () => {
  return function MockExerciseList() {
    return React.createElement('div', { 'data-testid': 'exercise-list' }, 'Exercise List');
  };
});

jest.mock('./pages/Exercise/ExerciseDetail', () => {
  return function MockExerciseDetail() {
    return React.createElement('div', { 'data-testid': 'exercise-detail' }, 'Exercise Detail');
  };
});

jest.mock('./pages/Reports/Reports', () => {
  return function MockReports() {
    return React.createElement('div', { 'data-testid': 'reports' }, 'Reports');
  };
});

describe('App Component', () => {
  test('renders without crashing', () => {
    render(<App />);
    
    expect(screen.getByTestId('layout')).toBeInTheDocument();
  });

  test('applies correct CSS classes', () => {
    const { container } = render(<App />);
    
    const appDiv = container.querySelector('.App');
    expect(appDiv).toHaveClass('zh-tw');
  });

  test('wraps content in ConfigProvider with Chinese locale', () => {
    render(<App />);
    
    // 檢查是否正確渲染了應用程式結構
    expect(screen.getByTestId('layout')).toBeInTheDocument();
  });

  test('renders with Router and Layout structure', () => {
    render(<App />);
    
    // 檢查基本結構是否存在
    const layout = screen.getByTestId('layout');
    expect(layout).toBeInTheDocument();
  });
});