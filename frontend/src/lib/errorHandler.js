/**
 * Formats API error responses for display
 * Handles both Pydantic validation errors and simple error messages
 */
export const formatErrorMessage = (error) => {
  if (!error.response?.data) {
    return error.message || 'An error occurred';
  }

  const { detail } = error.response.data;

  // If detail is an array (Pydantic validation errors)
  if (Array.isArray(detail)) {
    // Extract error messages from validation errors
    const messages = detail.map(err => {
      if (typeof err === 'string') return err;
      // Format: field - message
      const field = err.loc ? err.loc[err.loc.length - 1] : 'Field';
      return `${field}: ${err.msg}`;
    });
    return messages.join(', ');
  }

  // If detail is a string
  if (typeof detail === 'string') {
    return detail;
  }

  // Fallback
  return 'An error occurred';
};
