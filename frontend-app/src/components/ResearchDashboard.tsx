/**
 * Research Dashboard Component
 *
 * Displays an overview of research projects, members, and experiments
 * for the Batley Lab integration with WENDI.
 */

import React, { useState, useEffect } from 'react';
import axios from 'axios';

// Type definitions
interface ResearchProject {
  project_id: string;
  title: string;
  description?: string;
  member_ids: string[];
  paper_ids: string[];
  experiment_ids: string[];
  status: string;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
}

interface LabMember {
  user_id: string;
  name: string;
  role: string;
  permissions: string[];
  project_ids: string[];
  email?: string;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
}

interface Experiment {
  experiment_id: string;
  project_id: string;
  title: string;
  description?: string;
  protocol_reference?: string;
  data_reference?: string;
  status: string;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
}

// Configuration
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

/**
 * Main Research Dashboard Component
 */
const ResearchDashboard: React.FC = () => {
  const [projects, setProjects] = useState<ResearchProject[]>([]);
  const [members, setMembers] = useState<LabMember[]>([]);
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedProject, setSelectedProject] = useState<string | null>(null);

  // Fetch data on component mount
  useEffect(() => {
    fetchDashboardData();
  }, []);

  /**
   * Fetch all dashboard data from API
   */
  const fetchDashboardData = async () => {
    setLoading(true);
    setError(null);

    try {
      const [projectsRes, membersRes, experimentsRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/api/projects`),
        axios.get(`${API_BASE_URL}/api/members`),
        axios.get(`${API_BASE_URL}/api/experiments`),
      ]);

      setProjects(projectsRes.data);
      setMembers(membersRes.data);
      setExperiments(experimentsRes.data);
    } catch (err) {
      setError('Failed to load dashboard data. Please ensure the API is running.');
      console.error('Error fetching dashboard data:', err);
    } finally {
      setLoading(false);
    }
  };

  /**
   * Get member name by user_id
   */
  const getMemberName = (userId: string): string => {
    const member = members.find(m => m.user_id === userId);
    return member ? member.name : userId;
  };

  /**
   * Get experiments for a specific project
   */
  const getProjectExperiments = (projectId: string): Experiment[] => {
    return experiments.filter(exp => exp.project_id === projectId);
  };

  /**
   * Render loading state
   */
  if (loading) {
    return (
      <div style={styles.container}>
        <div style={styles.loading}>Loading Research Network data...</div>
      </div>
    );
  }

  /**
   * Render error state
   */
  if (error) {
    return (
      <div style={styles.container}>
        <div style={styles.error}>
          <h2>Error</h2>
          <p>{error}</p>
          <button onClick={fetchDashboardData} style={styles.button}>
            Retry
          </button>
        </div>
      </div>
    );
  }

  /**
   * Main render
   */
  return (
    <div style={styles.container}>
      {/* Header */}
      <header style={styles.header}>
        <h1>Research Network Dashboard</h1>
        <p>Batley Lab - UWA</p>
      </header>

      {/* Summary Statistics */}
      <div style={styles.statsContainer}>
        <div style={styles.statCard}>
          <h3>{projects.length}</h3>
          <p>Projects</p>
        </div>
        <div style={styles.statCard}>
          <h3>{members.length}</h3>
          <p>Lab Members</p>
        </div>
        <div style={styles.statCard}>
          <h3>{experiments.length}</h3>
          <p>Experiments</p>
        </div>
        <div style={styles.statCard}>
          <h3>
            {projects.reduce((sum, p) => sum + p.paper_ids.length, 0)}
          </h3>
          <p>Papers</p>
        </div>
      </div>

      {/* Projects List */}
      <section style={styles.section}>
        <h2>Research Projects</h2>
        {projects.length === 0 ? (
          <p>No projects found. Create a project using the API.</p>
        ) : (
          <div style={styles.projectsGrid}>
            {projects.map(project => (
              <div
                key={project.project_id}
                style={{
                  ...styles.projectCard,
                  ...(selectedProject === project.project_id ? styles.projectCardSelected : {})
                }}
                onClick={() => setSelectedProject(
                  selectedProject === project.project_id ? null : project.project_id
                )}
              >
                <div style={styles.projectHeader}>
                  <h3>{project.title}</h3>
                  <span style={styles.statusBadge(project.status)}>
                    {project.status}
                  </span>
                </div>

                {project.description && (
                  <p style={styles.projectDescription}>{project.description}</p>
                )}

                <div style={styles.projectMeta}>
                  <div style={styles.metaItem}>
                    <strong>Members:</strong> {project.member_ids.length}
                    {project.member_ids.length > 0 && (
                      <div style={styles.membersList}>
                        {project.member_ids.map(userId => (
                          <span key={userId} style={styles.memberTag}>
                            {getMemberName(userId)}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div style={styles.metaItem}>
                    <strong>Papers:</strong> {project.paper_ids.length}
                  </div>

                  <div style={styles.metaItem}>
                    <strong>Experiments:</strong> {project.experiment_ids.length}
                  </div>
                </div>

                {/* Expanded project details */}
                {selectedProject === project.project_id && (
                  <div style={styles.projectDetails}>
                    <h4>Experiments</h4>
                    {getProjectExperiments(project.project_id).length === 0 ? (
                      <p>No experiments yet.</p>
                    ) : (
                      <ul style={styles.experimentsList}>
                        {getProjectExperiments(project.project_id).map(exp => (
                          <li key={exp.experiment_id} style={styles.experimentItem}>
                            <strong>{exp.title}</strong>
                            <span style={styles.statusBadge(exp.status)}>
                              {exp.status}
                            </span>
                            {exp.protocol_reference && (
                              <div style={styles.reference}>
                                Protocol: {exp.protocol_reference}
                              </div>
                            )}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Lab Members Section */}
      <section style={styles.section}>
        <h2>Lab Members</h2>
        <div style={styles.membersGrid}>
          {members.map(member => (
            <div key={member.user_id} style={styles.memberCard}>
              <h4>{member.name}</h4>
              <p style={styles.memberRole}>{member.role}</p>
              <p style={styles.memberProjects}>
                {member.project_ids.length} project{member.project_ids.length !== 1 ? 's' : ''}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer style={styles.footer}>
        <p>
          <a href={`${API_BASE_URL}/docs`} target="_blank" rel="noopener noreferrer">
            API Documentation
          </a>
        </p>
      </footer>
    </div>
  );
};

/**
 * Styles
 */
const styles = {
  container: {
    maxWidth: '1200px',
    margin: '0 auto',
    padding: '20px',
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  } as React.CSSProperties,

  header: {
    textAlign: 'center' as const,
    marginBottom: '30px',
    paddingBottom: '20px',
    borderBottom: '2px solid #e0e0e0',
  } as React.CSSProperties,

  loading: {
    textAlign: 'center' as const,
    padding: '50px',
    fontSize: '18px',
    color: '#666',
  } as React.CSSProperties,

  error: {
    textAlign: 'center' as const,
    padding: '50px',
    color: '#d32f2f',
  } as React.CSSProperties,

  statsContainer: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
    gap: '20px',
    marginBottom: '40px',
  } as React.CSSProperties,

  statCard: {
    backgroundColor: '#f5f5f5',
    padding: '20px',
    borderRadius: '8px',
    textAlign: 'center' as const,
  } as React.CSSProperties,

  section: {
    marginBottom: '40px',
  } as React.CSSProperties,

  projectsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(350px, 1fr))',
    gap: '20px',
  } as React.CSSProperties,

  projectCard: {
    border: '1px solid #ddd',
    borderRadius: '8px',
    padding: '20px',
    cursor: 'pointer',
    transition: 'all 0.3s ease',
    backgroundColor: 'white',
  } as React.CSSProperties,

  projectCardSelected: {
    borderColor: '#1976d2',
    boxShadow: '0 4px 8px rgba(0,0,0,0.1)',
  } as React.CSSProperties,

  projectHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '10px',
  } as React.CSSProperties,

  projectDescription: {
    color: '#666',
    fontSize: '14px',
    marginBottom: '15px',
  } as React.CSSProperties,

  projectMeta: {
    fontSize: '14px',
  } as React.CSSProperties,

  metaItem: {
    marginBottom: '8px',
  } as React.CSSProperties,

  membersList: {
    marginTop: '5px',
    display: 'flex',
    flexWrap: 'wrap' as const,
    gap: '5px',
  } as React.CSSProperties,

  memberTag: {
    backgroundColor: '#e3f2fd',
    padding: '2px 8px',
    borderRadius: '12px',
    fontSize: '12px',
  } as React.CSSProperties,

  projectDetails: {
    marginTop: '15px',
    paddingTop: '15px',
    borderTop: '1px solid #e0e0e0',
  } as React.CSSProperties,

  experimentsList: {
    listStyle: 'none',
    padding: 0,
  } as React.CSSProperties,

  experimentItem: {
    padding: '10px',
    backgroundColor: '#f9f9f9',
    marginBottom: '8px',
    borderRadius: '4px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  } as React.CSSProperties,

  reference: {
    fontSize: '12px',
    color: '#666',
    marginTop: '5px',
  } as React.CSSProperties,

  statusBadge: (status: string) => ({
    padding: '4px 12px',
    borderRadius: '12px',
    fontSize: '12px',
    fontWeight: 'bold' as const,
    backgroundColor:
      status === 'active' || status === 'running' ? '#4caf50' :
      status === 'completed' ? '#2196f3' :
      status === 'planned' ? '#ff9800' :
      '#757575',
    color: 'white',
  }) as React.CSSProperties,

  membersGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
    gap: '15px',
  } as React.CSSProperties,

  memberCard: {
    border: '1px solid #ddd',
    borderRadius: '8px',
    padding: '15px',
    backgroundColor: 'white',
  } as React.CSSProperties,

  memberRole: {
    color: '#666',
    fontSize: '14px',
    textTransform: 'capitalize' as const,
  } as React.CSSProperties,

  memberProjects: {
    fontSize: '12px',
    color: '#999',
    marginTop: '5px',
  } as React.CSSProperties,

  button: {
    padding: '10px 20px',
    backgroundColor: '#1976d2',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    cursor: 'pointer',
    fontSize: '16px',
  } as React.CSSProperties,

  footer: {
    textAlign: 'center' as const,
    marginTop: '50px',
    paddingTop: '20px',
    borderTop: '1px solid #e0e0e0',
  } as React.CSSProperties,
};

export default ResearchDashboard;
