import React from 'react';
import { Tabs, TabList, TabPanels, Tab, TabPanel, Box } from '@chakra-ui/react';

interface TabData {
  label: string;
  content: React.ReactNode;
}

interface NavigationTabsProps {
  tabs: TabData[];
  defaultIndex?: number;
}

const NavigationTabs: React.FC<NavigationTabsProps> = ({ tabs, defaultIndex = 0 }) => {
  return (
    <Tabs variant="line" colorScheme="blue" defaultIndex={defaultIndex}>
      <Box borderBottomWidth="1px" borderBottomColor="gray.200">
        <TabList>
          {tabs.map((tab, index) => (
            <Tab
              key={index}
              fontWeight="medium"
              _selected={{
                color: 'blue.600',
                fontWeight: 'semibold',
                borderBottomColor: 'blue.500',
                borderBottomWidth: '3px'
              }}
              py={3}
              px={5}
            >
              {tab.label}
            </Tab>
          ))}
        </TabList>
      </Box>
      <TabPanels>
        {tabs.map((tab, index) => (
          <TabPanel key={index} pt={6} px={0}>
            {tab.content}
          </TabPanel>
        ))}
      </TabPanels>
    </Tabs>
  );
};

export default NavigationTabs;
